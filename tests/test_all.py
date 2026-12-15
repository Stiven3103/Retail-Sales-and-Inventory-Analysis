import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import analytics
import loader
from database import Repository, DuplicateError, NotFoundError, InsufficientStockError
from models import Product, Sale, ValidationError, UnknownProductError

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
d = lambda name: os.path.join(DATA, name)


class TestProductValidation(unittest.TestCase):
    def test_valid_product_defaults(self):
        p = Product("P1", "Soap", 50, 10)
        self.assertEqual((p.category, p.supplier), ("General", ""))

    def test_missing_price(self):
        with self.assertRaises(ValidationError):
            Product("P1", "Soap", "", 10)

    def test_negative_price(self):
        with self.assertRaises(ValidationError):
            Product("P1", "Soap", -5, 10)

    def test_text_price(self):
        with self.assertRaises(ValidationError):
            Product("P1", "Soap", "abc", 10)

    def test_blank_name(self):
        with self.assertRaises(ValidationError):
            Product("P1", "  ", 50, 10)

    def test_bad_product_id(self):
        for bad in ("", "P 1", "P/1", "X" * 30):
            with self.assertRaises(ValidationError):
                Product(bad, "Soap", 50, 10)

    def test_negative_or_fractional_stock(self):
        for bad in (-1, "2.5", "abc", ""):
            with self.assertRaises(ValidationError):
                Product("P1", "Soap", 50, bad)


class TestSaleValidation(unittest.TestCase):
    def test_negative_quantity(self):
        with self.assertRaises(ValidationError):
            Sale("S1", "P1", -2, "2026-01-01", 50)

    def test_zero_quantity(self):
        with self.assertRaises(ValidationError):
            Sale("S1", "P1", 0, "2026-01-01", 50)

    def test_fractional_quantity(self):
        with self.assertRaises(ValidationError):
            Sale("S1", "P1", "1.5", "2026-01-01", 50)

    def test_invalid_dates(self):
        for bad in ("2026-02-30", "01/02/2026", "tomorrow", ""):
            with self.assertRaises(ValidationError):
                Sale("S1", "P1", 1, bad, 50)

    def test_discount_range(self):
        with self.assertRaises(ValidationError):
            Sale("S1", "P1", 1, "2026-01-01", 50, 150)

    def test_revenue_with_discount(self):
        self.assertEqual(Sale("S1", "P1", 4, "2026-01-01", 100, 10).revenue, 360.0)


class RepoTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repository(os.path.join(self.tmp.name, "t.db"))

    def tearDown(self):
        self.tmp.cleanup()


class TestRepository(RepoTestCase):
    def test_duplicate_product(self):
        self.repo.add_product(Product("P1", "Soap", 50, 10))
        with self.assertRaises(DuplicateError):
            self.repo.add_product(Product("P1", "Other", 60, 5))

    def test_duplicate_sale(self):
        self.repo.add_product(Product("P1", "Soap", 50, 10))
        self.repo.add_sale(Sale("S1", "P1", 1, "2026-01-01", 50))
        with self.assertRaises(DuplicateError):
            self.repo.add_sale(Sale("S1", "P1", 2, "2026-01-02", 50))

    def test_unknown_product_in_sale(self):
        with self.assertRaises(UnknownProductError):
            self.repo.add_sale(Sale("S1", "NOPE", 1, "2026-01-01", 50))

    def test_live_sale_reduces_stock(self):
        self.repo.add_product(Product("P1", "Soap", 50, 10))
        self.repo.add_sale(Sale("S1", "P1", 3, "2026-01-01", 50), reduce_stock=True)
        self.assertEqual(self.repo.get_product("P1").stock, 7)

    def test_historical_sale_keeps_stock(self):
        self.repo.add_product(Product("P1", "Soap", 50, 10))
        self.repo.add_sale(Sale("S1", "P1", 3, "2026-01-01", 50))
        self.assertEqual(self.repo.get_product("P1").stock, 10)

    def test_insufficient_stock(self):
        self.repo.add_product(Product("P1", "Soap", 50, 2))
        with self.assertRaises(InsufficientStockError):
            self.repo.add_sale(Sale("S1", "P1", 5, "2026-01-01", 50), reduce_stock=True)
        self.assertEqual(self.repo.get_product("P1").stock, 2)
        self.assertEqual(len(self.repo.sales_df()), 0)

    def test_update_and_missing_update(self):
        self.repo.add_product(Product("P1", "Soap", 50, 10))
        self.repo.update_product(Product("P1", "Soap", 55, 12))
        self.assertEqual(self.repo.get_product("P1").price, 55)
        with self.assertRaises(NotFoundError):
            self.repo.update_product(Product("ZZ", "X", 1, 1))

    def test_search(self):
        self.repo.add_product(Product("P1", "Basmati Rice", 50, 10, "Grocery"))
        self.assertEqual(len(self.repo.search_products("rice")), 1)
        self.assertEqual(len(self.repo.search_products("P1")), 1)
        self.assertEqual(self.repo.search_products("zzz"), [])

    def test_next_sale_id(self):
        self.repo.add_product(Product("P1", "Soap", 50, 10))
        self.assertEqual(self.repo.next_sale_id(), "S0001")
        self.repo.add_sale(Sale("S0001", "P1", 1, "2026-01-01", 50))
        self.assertEqual(self.repo.next_sale_id(), "S0002")


class TestLoader(RepoTestCase):
    def test_load_sample_files(self):
        self.assertEqual(loader.load_products(self.repo, d("products.csv")), (15, []))
        self.assertEqual(loader.load_products(self.repo, d("products.json")), (3, []))
        n, errors = loader.load_sales(self.repo, d("sales.csv"))
        self.assertEqual((n, errors), (133, []))
        self.assertEqual(loader.load_sales(self.repo, d("sales_aug.json")), (10, []))

    def test_empty_missing_unsupported_malformed(self):
        for path, word in [(d("empty_file.csv"), "empty"), ("nope.csv", "not found"),
                           (d("malformed.json"), "malformed"), (__file__, "unsupported")]:
            n, errors = loader.load_products(self.repo, path)
            self.assertEqual(n, 0)
            self.assertIn(word, errors[0].lower())

    def test_missing_columns(self):
        n, errors = loader.load_sales(self.repo, d("products.csv"))
        self.assertEqual(n, 0)
        self.assertIn("missing required column", errors[0].lower())

    def test_bad_products_file(self):
        n, errors = loader.load_products(self.repo, d("bad_products.csv"))
        self.assertEqual(n, 1)
        self.assertEqual(len(errors), 7)

    def test_bad_sales_file(self):
        loader.load_products(self.repo, d("products.csv"))
        n, errors = loader.load_sales(self.repo, d("bad_sales.csv"))
        self.assertEqual(n, 1)
        self.assertEqual(len(errors), 7)
        self.assertTrue(any("Unknown product ID" in e for e in errors))

    def test_rejections_are_logged(self):
        with self.assertLogs("retail", level="WARNING") as cm:
            loader.load_products(self.repo, d("bad_products.csv"))
        self.assertEqual(len(cm.records), 7)


class TestAnalytics(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.repo.add_product(Product("A", "Alpha", 100, 3, "Cat1"))
        self.repo.add_product(Product("B", "Beta", 50, 10, "Cat2"))
        self.repo.add_product(Product("C", "Gamma", 20, 50, "Cat2"))
        for sid, pid, q, dt in [("1", "A", 2, "2026-01-10"), ("2", "B", 5, "2026-01-20"),
                                ("3", "A", 1, "2026-03-05")]:      # no sales in February
            self.repo.add_sale(Sale(sid, pid, q, dt, self.repo.get_product(pid).price))
        self.sales = self.repo.sales_df()
        self.products = self.repo.products_df()

    def test_summary(self):
        s = analytics.summary(self.sales)
        self.assertEqual((s["transactions"], s["units_sold"], s["total_revenue"]), (3, 8, 550.0))

    def test_month_without_sales_is_zero_filled(self):
        m = analytics.monthly_revenue(self.sales)
        self.assertEqual(list(m["month"]), ["2026-01", "2026-02", "2026-03"])
        self.assertEqual(m.loc[m["month"] == "2026-02", "revenue"].iloc[0], 0)

    def test_month_detail(self):
        self.assertIsNone(analytics.month_detail(self.sales, "2026-02"))
        self.assertEqual(analytics.month_detail(self.sales, "2026-01")["revenue"], 450.0)

    def test_top_products(self):
        top = analytics.top_products(self.sales, 1)
        self.assertEqual(top.iloc[0]["product_id"], "A")   # 300 vs 250
        top_units = analytics.top_products(self.sales, 1, by="units_sold")
        self.assertEqual(top_units.iloc[0]["product_id"], "B")  # 5 units

    def test_low_stock_is_strictly_below_level(self):
        self.assertEqual(list(analytics.low_stock(self.products, 10)["product_id"]), ["A"])
        self.assertEqual(list(analytics.low_stock(self.products, 11)["product_id"]), ["A", "B"])
        self.assertTrue(analytics.low_stock(self.products, 0).empty)

    def test_products_without_sales(self):
        self.assertEqual(list(analytics.products_without_sales(self.products, self.sales)["product_id"]), ["C"])

    def test_empty_data(self):
        empty = Repository(os.path.join(self.tmp.name, "e.db"))
        s, p = empty.sales_df(), empty.products_df()
        self.assertIsNone(analytics.summary(s))
        self.assertTrue(analytics.monthly_revenue(s).empty)
        self.assertTrue(analytics.top_products(s).empty)
        self.assertTrue(analytics.low_stock(p, 10).empty)


if __name__ == "__main__":
    unittest.main(verbosity=2)
