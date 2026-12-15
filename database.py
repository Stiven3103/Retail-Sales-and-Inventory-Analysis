"""SQLite repository for products and sales."""
import logging
import os
import sqlite3
from contextlib import contextmanager
import pandas as pd
from models import UnknownProductError

log = logging.getLogger("retail")
log.addHandler(logging.NullHandler())
SCHEMA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


class DuplicateError(Exception):
    pass


class NotFoundError(Exception):
    pass


class InsufficientStockError(Exception):
    pass


class Repository:
    def __init__(self, db_path="data/retail.db"):
        self.db_path = db_path
        folder = os.path.dirname(db_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(SCHEMA_FILE, encoding="utf-8") as f:
            schema = f.read()
        with self._conn() as con:
            con.executescript(schema)

    @contextmanager
    def _conn(self):
        con = sqlite3.connect(self.db_path)
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    # ---------- products ----------
    @staticmethod
    def _row_to_product(row):
        from models import Product
        return Product(row[0], row[1], row[3], row[4], row[2], row[5])

    def add_product(self, p):
        try:
            with self._conn() as con:
                con.execute("INSERT INTO products VALUES (?,?,?,?,?,?)",
                            (p.product_id, p.name, p.category, p.price, p.stock, p.supplier))
        except sqlite3.IntegrityError:
            raise DuplicateError(f"Product {p.product_id} already exists.")
        log.info("Product added: %s", p.product_id)

    def update_product(self, p):
        with self._conn() as con:
            cur = con.execute(
                "UPDATE products SET name=?, category=?, price=?, stock=?, supplier=? WHERE product_id=?",
                (p.name, p.category, p.price, p.stock, p.supplier, p.product_id))
            if cur.rowcount == 0:
                raise NotFoundError(f"Product {p.product_id} not found.")
        log.info("Product updated: %s", p.product_id)

    def get_product(self, product_id):
        with self._conn() as con:
            row = con.execute("SELECT * FROM products WHERE product_id=?", (product_id,)).fetchone()
        return self._row_to_product(row) if row else None

    def search_products(self, text):
        with self._conn() as con:
            rows = con.execute(
                "SELECT * FROM products WHERE product_id=? OR name LIKE ? OR category LIKE ? ORDER BY product_id",
                (text, f"%{text}%", f"%{text}%")).fetchall()
        return [self._row_to_product(r) for r in rows]

    def all_products(self):
        with self._conn() as con:
            rows = con.execute("SELECT * FROM products ORDER BY product_id").fetchall()
        return [self._row_to_product(r) for r in rows]

    # ---------- sales ----------
    def add_sale(self, sale, reduce_stock=False):
        """Insert a sale. With reduce_stock=True (live sale at the counter) stock is checked and reduced.
        Bulk-loaded historical sales do NOT change stock, because the product file holds current stock."""
        with self._conn() as con:
            row = con.execute("SELECT stock FROM products WHERE product_id=?", (sale.product_id,)).fetchone()
            if row is None:
                raise UnknownProductError(f"Unknown product ID '{sale.product_id}'.")
            if reduce_stock and row[0] < sale.quantity:
                raise InsufficientStockError(
                    f"Only {row[0]} unit(s) of {sale.product_id} in stock, cannot sell {sale.quantity}.")
            try:
                con.execute("INSERT INTO sales VALUES (?,?,?,?,?,?,?)",
                            (sale.sale_id, sale.product_id, sale.quantity, sale.sale_date,
                             sale.unit_price, sale.discount_pct, sale.revenue))
            except sqlite3.IntegrityError:
                raise DuplicateError(f"Sale {sale.sale_id} already exists.")
            if reduce_stock:
                con.execute("UPDATE products SET stock = stock - ? WHERE product_id=?",
                            (sale.quantity, sale.product_id))

    def next_sale_id(self):
        with self._conn() as con:
            n = con.execute("SELECT COUNT(*) FROM sales").fetchone()[0] + 1
            while con.execute("SELECT 1 FROM sales WHERE sale_id=?", (f"S{n:04d}",)).fetchone():
                n += 1
        return f"S{n:04d}"

    # ---------- DataFrames for analysis ----------
    def products_df(self):
        with self._conn() as con:
            return pd.read_sql("SELECT * FROM products ORDER BY product_id", con)

    def sales_df(self):
        with self._conn() as con:
            df = pd.read_sql(
                "SELECT s.*, p.name, p.category FROM sales s JOIN products p ON p.product_id = s.product_id "
                "ORDER BY s.sale_date, s.sale_id", con)
        df["sale_date"] = pd.to_datetime(df["sale_date"])
        return df
