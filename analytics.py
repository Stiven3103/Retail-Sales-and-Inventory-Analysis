"""Pandas calculations: totals, revenue by product, monthly revenue, top sellers, low stock."""
import pandas as pd


def summary(sales):
    if sales.empty:
        return None
    gross = (sales["quantity"] * sales["unit_price"]).sum()
    revenue = sales["revenue"].sum()
    return {
        "transactions": int(len(sales)),
        "units_sold": int(sales["quantity"].sum()),
        "total_revenue": round(float(revenue), 2),
        "average_sale_value": round(float(sales["revenue"].mean()), 2),
        "discounts_given": round(float(gross - revenue), 2),
        "first_sale": sales["sale_date"].min().date().isoformat(),
        "last_sale": sales["sale_date"].max().date().isoformat(),
    }


def revenue_by_product(sales):
    if sales.empty:
        return pd.DataFrame(columns=["product_id", "name", "units_sold", "revenue"])
    g = sales.groupby(["product_id", "name"], as_index=False).agg(
        units_sold=("quantity", "sum"), revenue=("revenue", "sum"))
    g["revenue"] = g["revenue"].round(2)
    return g.sort_values("revenue", ascending=False).reset_index(drop=True)


def top_products(sales, n=5, by="revenue"):
    return revenue_by_product(sales).sort_values(
        [by, "revenue"], ascending=False).head(n).reset_index(drop=True)


def category_revenue(sales):
    if sales.empty:
        return pd.DataFrame(columns=["category", "units_sold", "revenue"])
    g = sales.groupby("category", as_index=False).agg(
        units_sold=("quantity", "sum"), revenue=("revenue", "sum"))
    g["revenue"] = g["revenue"].round(2)
    return g.sort_values("revenue", ascending=False).reset_index(drop=True)


def monthly_revenue(sales):
    """One row per month between the first and last sale; months with no sales show zeros."""
    cols = ["month", "transactions", "units_sold", "revenue"]
    if sales.empty:
        return pd.DataFrame(columns=cols)
    m = sales.groupby(sales["sale_date"].dt.to_period("M")).agg(
        transactions=("sale_id", "count"), units_sold=("quantity", "sum"), revenue=("revenue", "sum"))
    m = m.reindex(pd.period_range(m.index.min(), m.index.max(), freq="M"), fill_value=0)
    m.index = m.index.astype(str)
    m.index.name = "month"
    m["revenue"] = m["revenue"].round(2)
    return m.reset_index()[cols]


def month_detail(sales, month):
    """Details for one 'YYYY-MM' month, or None if there were no sales."""
    if sales.empty:
        return None
    part = sales[sales["sale_date"].dt.strftime("%Y-%m") == month]
    if part.empty:
        return None
    top = revenue_by_product(part).iloc[0]
    return {"month": month, "transactions": int(len(part)), "units_sold": int(part["quantity"].sum()),
            "revenue": round(float(part["revenue"].sum()), 2),
            "top_product": f"{top['name']} (Rs.{top['revenue']:,.2f})"}


def low_stock(products, reorder_level):
    """Products whose stock is strictly below the reorder level, lowest stock first."""
    cols = ["product_id", "name", "category", "stock", "supplier", "shortfall"]
    if products.empty:
        return pd.DataFrame(columns=cols)
    low = products[products["stock"] < reorder_level].copy()
    low["shortfall"] = reorder_level - low["stock"]
    return low.sort_values(["stock", "product_id"])[cols].reset_index(drop=True)


def products_without_sales(products, sales):
    sold = set(sales["product_id"]) if not sales.empty else set()
    return products[~products["product_id"].isin(sold)][["product_id", "name"]].reset_index(drop=True)
