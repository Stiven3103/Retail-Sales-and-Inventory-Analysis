# 5-Minute Demonstration Plan

| Time | Show | Say |
|---|---|---|
| 0:00-0:30 | Problem and module diagram | Shop cannot see best sellers, low stock or monthly revenue |
| 0:30-1:15 | Option 6 then 7 | Products must load before sales; CSV and JSON both work |
| 1:15-2:15 | Validation | Option 5 with unknown ID P999, quantity -2, date 2026-13-45; option 1 with a duplicate ID and missing price |
| 2:15-2:45 | Stock rule | Sell more than the stock of P013: refused, stock unchanged |
| 2:45-3:30 | Option 8 and 9 | Top products, revenue by category; monthly revenue shows April = 0; enter 2026-04 |
| 3:30-4:00 | Option 10 | Reorder level 10, export low_stock.csv |
| 4:00-4:30 | Bad files | Load data/bad_sales.csv: 1 imported, 7 rejected; open logs/retail.log |
| 4:30-5:00 | Option 11, 12 and tests | Charts, report, then run the unit tests: 35 OK |

**Be ready to explain:** why sale files do not change stock, why unit price is stored on each sale,
how monthly revenue fills empty months, what "below reorder level" means, and which errors are handled.
