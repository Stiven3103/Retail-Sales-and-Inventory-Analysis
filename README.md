# Retail Sales and Inventory Analysis

A menu-driven Python tool for a small retail shop. It loads product and sales data from
CSV or JSON, validates every record, stores valid data in SQLite, and produces sales
summaries, inventory alerts, charts and a printable report.

## Features
**Core:** Product and Sale classes · CSV and JSON loading · validation of product IDs, quantities,
prices and dates · SQLite storage · product search/update · Pandas analysis (total sales, revenue by
product, monthly revenue, top sellers) · low-stock alerts with a user-defined reorder level ·
Matplotlib charts · logging of every rejected record · unit tests.

**Optional enhancements included:** discount calculation (per-sale discount %) ·
supplier details on products · CSV export of low-stock products.

## Project structure
```
retail_analysis/
├── main.py          Menu-driven application (entry point)
├── models.py        Product and Sale classes + all validation rules
├── database.py      SQLite repository (products, sales, stock updates)
├── loader.py        CSV/JSON loading with per-record validation
├── analytics.py     Pandas calculations
├── charts.py        Matplotlib charts
├── report.py        Sales and inventory report builder
├── logger_config.py Logging setup (writes logs/retail.log)
├── schema.sql       Database creation script
├── requirements.txt
├── data/            products.csv, products.json, sales.csv, sales_aug.json, retail.db (sample DB)
│                    + edge-case files: bad_products.csv, bad_sales.csv, malformed.json, empty_file.csv
├── tests/test_all.py   35 unittest test cases
├── logs/retail.log     Sample log from a demo session
├── outputs/            Charts, report, low_stock.csv, sample_run.txt, sample_test_results.txt
└── DEMO_SCRIPT.md      5-minute demonstration plan
```

## Setup and run
```bash
pip install -r requirements.txt
python main.py
```
**Quick start:** the zip already contains a populated sample database, so options 4, 8, 9, 10, 11
and 12 work immediately. To start from scratch, delete `data/retail.db`, then use
option **6** (load products) **before** option **7** (load sales), pressing Enter to accept the default sample files.

> Sales can only be loaded for products that already exist, so always load products first.

## Run the tests
```bash
python -m unittest discover -s tests -v
```

## File formats
**Products CSV** (required: `product_id,name,price,stock`; optional: `category,supplier`)
```
product_id,name,category,price,stock,supplier
P001,Basmati Rice 5kg,Grocery,450,40,Agro Foods Ltd
```
**Sales CSV** (required: `sale_id,product_id,quantity,sale_date`; optional: `discount_pct`)
```
sale_id,product_id,quantity,sale_date,discount_pct
S0001,P001,2,2026-01-05,10
```
**JSON** uses the same field names, as a list of objects or wrapped in `{"products": [...]}` / `{"sales": [...]}`.

## Business rules
* Dates use `YYYY-MM-DD` and must be real calendar dates.
* Quantity must be a whole number of at least 1; stock a whole number of at least 0; price greater than 0.
* Revenue = quantity x unit price x (1 - discount/100). The unit price is saved with each sale, so later price changes do not alter history.
* **Low stock** means stock is **strictly below** the reorder level you enter.
* A sale recorded with menu option 5 **reduces stock** and is refused if stock is insufficient.
  Sales loaded from files are historical, so they **do not** change stock (the products file holds current stock).
* Months with no sales appear as zero rows in the monthly revenue table and chart.

## Test cases covered
| Scenario | Expected behaviour |
|---|---|
| Unknown product ID in a sale | Rejected: "Unknown product ID" |
| Negative, zero or fractional quantity | Rejected with a clear message |
| Invalid date (2026-02-30, wrong format, blank) | Rejected |
| Duplicate product ID / duplicate sale ID | Rejected (menu, database and file loading) |
| Missing, negative or non-numeric price | Rejected |
| No sales for a month | Shown as zero in the monthly table; "No sales recorded for 2026-04" for a single month |
| Selling more than available stock | Refused; stock and sales unchanged |
| Empty, missing, malformed or unsupported file | Friendly message, logged, no crash |
| File with a mix of good and bad rows | Good rows imported; each bad row reported with its row number and logged |
| No data at all | Summaries and charts say "No records" instead of crashing |

## Logging
`logs/retail.log` records application start/stop, products added, file import totals,
every rejected record (WARNING) and unusable files (ERROR). Example line:
```
2026-12-15 14:53:19 | WARNING | Sales file 'bad_sales.csv' - Row 4: Unknown product ID 'P999'.
```

## Screenshots
`outputs/sample_run.txt` is a full captured session and `outputs/*.png` are the generated charts.
**For submission, take real screenshots** of: loading data, validation errors, the sales summary,
low-stock alert, and the charts.

## Design notes
* Models validate themselves, so invalid data can never reach the database.
* `database.py` is the only module that touches SQLite; `analytics.py` works on DataFrames only and is easy to test.
* Loading and live sales are separate paths on purpose (see the stock rule above).
