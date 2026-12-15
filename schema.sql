-- Database creation script for the Retail Sales and Inventory Analysis tool.
-- Run automatically by database.py; can also be run manually:  sqlite3 data/retail.db < schema.sql
CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    category   TEXT NOT NULL DEFAULT 'General',
    price      REAL NOT NULL CHECK (price > 0),
    stock      INTEGER NOT NULL CHECK (stock >= 0),
    supplier   TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id      TEXT PRIMARY KEY,
    product_id   TEXT NOT NULL REFERENCES products(product_id),
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    sale_date    TEXT NOT NULL,              -- ISO format YYYY-MM-DD
    unit_price   REAL NOT NULL,              -- price at time of sale
    discount_pct REAL NOT NULL DEFAULT 0 CHECK (discount_pct BETWEEN 0 AND 100),
    revenue      REAL NOT NULL               -- quantity * unit_price * (1 - discount/100)
);

CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sale_date);
CREATE INDEX IF NOT EXISTS idx_sales_product ON sales(product_id);
