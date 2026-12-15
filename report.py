"""Builds the printable sales and inventory report."""
from datetime import datetime
import analytics


def build_report(products, sales, reorder_level):
    out = ["=" * 64, "  SALES AND INVENTORY REPORT",
           f"  Generated: {datetime.now():%Y-%m-%d %H:%M}", "=" * 64, ""]
    s = analytics.summary(sales)
    out.append("1. SALES SUMMARY")
    if s is None:
        out.append("   No sales recorded.")
    else:
        out += [f"   Period             : {s['first_sale']} to {s['last_sale']}",
                f"   Transactions       : {s['transactions']}",
                f"   Units sold         : {s['units_sold']}",
                f"   Total revenue      : Rs.{s['total_revenue']:,.2f}",
                f"   Average sale value : Rs.{s['average_sale_value']:,.2f}",
                f"   Discounts given    : Rs.{s['discounts_given']:,.2f}"]
    out += ["", "2. MONTHLY REVENUE", analytics.monthly_revenue(sales).to_string(index=False),
            "", "3. TOP 5 PRODUCTS BY REVENUE", analytics.top_products(sales, 5).to_string(index=False),
            "", "4. TOP 5 PRODUCTS BY UNITS SOLD",
            analytics.top_products(sales, 5, by="units_sold").to_string(index=False),
            "", "5. REVENUE BY CATEGORY", analytics.category_revenue(sales).to_string(index=False)]
    low = analytics.low_stock(products, reorder_level)
    out += ["", f"6. LOW-STOCK ALERTS (stock below {reorder_level})"]
    out.append(low.to_string(index=False) if not low.empty else "   All products are adequately stocked.")
    unsold = analytics.products_without_sales(products, sales)
    out += ["", "7. PRODUCTS WITH NO SALES"]
    out.append(unsold.to_string(index=False) if not unsold.empty else "   Every product has sold at least once.")
    return "\n".join(out) + "\n"
