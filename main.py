"""Retail Sales and Inventory Analysis - menu-driven application.

Run:  python main.py
"""
import re
from datetime import date
import pandas as pd
import analytics
import charts
import loader
import report
from database import Repository, DuplicateError, NotFoundError, InsufficientStockError
from logger_config import setup_logging
from models import (Product, Sale, ValidationError, UnknownProductError, clean_id, clean_text,
                    clean_price, clean_int, clean_date, clean_discount)

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

MENU = """
============ RETAIL SALES & INVENTORY ============
 1. Add product             7. Load sales (CSV/JSON)
 2. Update product          8. Sales summary & top products
 3. Search product          9. Monthly revenue
 4. List all products      10. Low-stock alerts
 5. Record a sale          11. Show charts
 6. Load products          12. Generate full report
    (CSV/JSON)              0. Exit
=================================================="""


def ask(label, cleaner, default=None):
    """Keep asking until the cleaner accepts the input. Blank input uses `default` if given."""
    while True:
        raw = input(f"{label}: ")
        if default is not None and not raw.strip():
            raw = str(default)
        try:
            return cleaner(raw)
        except ValidationError as exc:
            print(f"  ! {exc}")


def add_product(repo):
    pid = ask("Product ID", lambda v: clean_id("Product ID", v))
    if repo.get_product(pid):
        print(f"  ! Product {pid} already exists. Use Update instead.")
        return
    name = ask("Name", lambda v: clean_text("Product name", v))
    category = ask("Category [General]", lambda v: clean_text("Category", v, False), "General")
    price = ask("Price (Rs.)", clean_price)
    stock = ask("Opening stock", lambda v: clean_int("Stock", v, 0))
    supplier = input("Supplier (optional): ").strip()
    p = Product(pid, name, price, stock, category, supplier)
    repo.add_product(p)
    print(f"Saved. {p}")


def update_product(repo):
    pid = ask("Product ID to update", lambda v: clean_id("Product ID", v))
    cur = repo.get_product(pid)
    if not cur:
        print(f"  ! Product {pid} not found.")
        return
    print(f"Current: {cur}\n(press Enter to keep the current value)")
    name = ask(f"Name [{cur.name}]", lambda v: clean_text("Product name", v), cur.name)
    category = ask(f"Category [{cur.category}]", lambda v: clean_text("Category", v, False), cur.category)
    price = ask(f"Price [{cur.price:g}]", clean_price, cur.price)
    stock = ask(f"Stock [{cur.stock}]", lambda v: clean_int("Stock", v, 0), cur.stock)
    sup = input(f"Supplier [{cur.supplier or '-'}]: ").strip() or cur.supplier
    p = Product(pid, name, price, stock, category, sup)
    repo.update_product(p)
    print(f"Updated. {p}")


def search_product(repo):
    text = ask("Product ID, name or category", lambda v: clean_text("Search text", v))
    found = repo.search_products(text)
    if not found:
        print("No matching product found.")
    for p in found:
        print(p)


def list_products(repo):
    df = repo.products_df()
    print(df.to_string(index=False) if not df.empty else "No products yet.")


def record_sale(repo):
    pid = ask("Product ID", lambda v: clean_id("Product ID", v))
    product = repo.get_product(pid)
    if not product:
        print(f"  ! Unknown product ID '{pid}'.")
        return
    print(f"  {product.name} - Rs.{product.price:g} - {product.stock} in stock")
    qty = ask("Quantity", lambda v: clean_int("Quantity", v, 1))
    disc = ask("Discount % [0]", clean_discount, "0")
    when = ask(f"Sale date YYYY-MM-DD [{date.today().isoformat()}]", clean_date, date.today().isoformat())
    sale = Sale(repo.next_sale_id(), pid, qty, when, product.price, disc)
    try:
        repo.add_sale(sale, reduce_stock=True)
    except InsufficientStockError as exc:
        print(f"  ! {exc}")
        return
    print(f"Sale {sale.sale_id} recorded. Revenue Rs.{sale.revenue:,.2f}. "
          f"Stock left: {product.stock - qty}")


def _load(repo, loader_fn, default):
    path = input(f"File path [{default}]: ").strip() or default
    n, errors = loader_fn(repo, path)
    print(f"Imported {n} record(s). Rejected {len(errors)}.")
    for e in errors:
        print(f"  ! {e}")
    if errors:
        print("  (details logged to logs/retail.log)")


def load_products(repo):
    _load(repo, loader.load_products, "data/products.csv")


def load_sales(repo):
    _load(repo, loader.load_sales, "data/sales.csv")


def sales_summary(repo):
    sales = repo.sales_df()
    s = analytics.summary(sales)
    if not s:
        print("No sales recorded yet.")
        return
    n = ask("How many top products to show [5]", lambda v: clean_int("Number", v, 1), 5)
    print("\n--- SALES SUMMARY ---")
    print(f"Period             : {s['first_sale']} to {s['last_sale']}")
    print(f"Transactions       : {s['transactions']}")
    print(f"Units sold         : {s['units_sold']}")
    print(f"Total revenue      : Rs.{s['total_revenue']:,.2f}")
    print(f"Average sale value : Rs.{s['average_sale_value']:,.2f}")
    print(f"Discounts given    : Rs.{s['discounts_given']:,.2f}")
    print(f"\nTop {n} products by revenue:")
    print(analytics.top_products(sales, n).to_string(index=False))
    print(f"\nTop {n} products by units sold:")
    print(analytics.top_products(sales, n, by="units_sold").to_string(index=False))
    print("\nRevenue by category:")
    print(analytics.category_revenue(sales).to_string(index=False))


def monthly_revenue(repo):
    sales = repo.sales_df()
    if sales.empty:
        print("No sales recorded yet.")
        return
    month = input("Month YYYY-MM (press Enter for all months): ").strip()
    if not month:
        print(analytics.monthly_revenue(sales).to_string(index=False))
        return
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        print("  ! Month must look like 2026-03.")
        return
    d = analytics.month_detail(sales, month)
    if d is None:
        print(f"No sales recorded for {month}.")
    else:
        print(f"{month}: {d['transactions']} sales, {d['units_sold']} units, "
              f"revenue Rs.{d['revenue']:,.2f}. Top product: {d['top_product']}")


def low_stock(repo):
    level = ask("Reorder level [10]", lambda v: clean_int("Reorder level", v, 0), 10)
    low = analytics.low_stock(repo.products_df(), level)
    if low.empty:
        print(f"No products below the reorder level of {level}.")
        return
    print(f"\n{len(low)} product(s) below reorder level {level}:")
    print(low.to_string(index=False))
    if input("Export to outputs/low_stock.csv? (y/n): ").strip().lower() == "y":
        low.to_csv("outputs/low_stock.csv", index=False)
        print("Saved outputs/low_stock.csv")


def show_charts(repo):
    sales = repo.sales_df()
    if sales.empty:
        print("No sales to chart.")
        return
    p1 = charts.monthly_revenue_chart(analytics.monthly_revenue(sales))
    p2 = charts.top_products_chart(analytics.top_products(sales, 8))
    print(f"Charts saved: {p1}, {p2}")


def full_report(repo):
    level = ask("Reorder level for the report [10]", lambda v: clean_int("Reorder level", v, 0), 10)
    text = report.build_report(repo.products_df(), repo.sales_df(), level)
    path = "outputs/sales_inventory_report.txt"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Report saved to {path}")


ACTIONS = {"1": add_product, "2": update_product, "3": search_product, "4": list_products,
           "5": record_sale, "6": load_products, "7": load_sales, "8": sales_summary,
           "9": monthly_revenue, "10": low_stock, "11": show_charts, "12": full_report}


def main():
    log = setup_logging()
    log.info("Application started")
    repo = Repository()
    while True:
        print(MENU)
        try:
            choice = input("Enter choice: ").strip()
        except EOFError:
            break
        if choice == "0":
            print("Goodbye!")
            break
        action = ACTIONS.get(choice)
        if not action:
            print("  ! Invalid choice, please enter a number from the menu.")
            continue
        try:
            action(repo)
        except (DuplicateError, NotFoundError, InsufficientStockError, ValidationError) as exc:
            print(f"  ! {exc}")
            log.warning("Action %s failed: %s", choice, exc)
        except Exception as exc:  # last-resort safety net so the menu never crashes
            print(f"  ! Unexpected error: {exc}")
            log.exception("Unexpected error in action %s", choice)
    log.info("Application closed")


if __name__ == "__main__":
    main()
