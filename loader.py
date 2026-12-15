"""Load product and sales records from CSV or JSON files, validating every record."""
import json
import logging
import os
import pandas as pd
from database import DuplicateError, Repository
from models import Product, Sale, ValidationError, UnknownProductError, clean_id

log = logging.getLogger("retail")
log.addHandler(logging.NullHandler())

PRODUCT_COLUMNS = {"product_id", "name", "price", "stock"}
SALE_COLUMNS = {"sale_id", "product_id", "quantity", "sale_date"}


class DataFileError(Exception):
    """The file itself is unusable (missing, empty, malformed, wrong type)."""


def read_records(path, list_key, required_columns):
    """Return (records, first_label_number) from a CSV or JSON file."""
    if not os.path.exists(path):
        raise DataFileError(f"File not found: {path}")
    if os.path.getsize(path) == 0:
        raise DataFileError("The file is empty.")
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        try:
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
        except pd.errors.EmptyDataError:
            raise DataFileError("The file is empty.")
        except Exception as exc:
            raise DataFileError(f"Could not read CSV file: {exc}")
        missing = required_columns - set(df.columns)
        if missing:
            raise DataFileError(f"Missing required column(s): {', '.join(sorted(missing))}")
        records, first = df.to_dict("records"), 2      # row 1 is the header
    elif ext == ".json":
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as exc:
            raise DataFileError(f"Malformed JSON ({exc.msg}, line {exc.lineno}).")
        except OSError as exc:
            raise DataFileError(f"Could not read file: {exc}")
        if isinstance(data, dict):
            data = data.get(list_key)
        if not isinstance(data, list):
            raise DataFileError(f"JSON must be a list of records (or an object with a '{list_key}' list).")
        records, first = data, 1
    else:
        raise DataFileError(f"Unsupported file type '{ext}'. Use .csv or .json.")
    if not records:
        raise DataFileError("The file has no records.")
    return records, first


def _process(path, list_key, required, build_and_save, kind):
    try:
        records, first = read_records(path, list_key, required)
    except DataFileError as exc:
        log.error("%s file '%s' rejected: %s", kind, path, exc)
        return 0, [str(exc)]
    imported, errors = 0, []
    for i, rec in enumerate(records):
        label = f"Record {i + first}" if path.lower().endswith(".json") else f"Row {i + first}"
        try:
            if not isinstance(rec, dict):
                raise ValidationError("Record is not a JSON object.")
            build_and_save(rec)
            imported += 1
        except (ValidationError, DuplicateError) as exc:
            msg = f"{label}: {exc}"
            errors.append(msg)
            log.warning("%s file '%s' - %s", kind, os.path.basename(path), msg)
    log.info("%s file '%s': %d imported, %d rejected", kind, os.path.basename(path), imported, len(errors))
    return imported, errors


def load_products(repo, path):
    return _process(path, "products", PRODUCT_COLUMNS,
                    lambda rec: repo.add_product(Product.from_dict(rec)), "Product")


def load_sales(repo, path):
    def save(rec):
        pid = clean_id("Product ID", rec.get("product_id"))
        product = repo.get_product(pid)
        if product is None:
            raise UnknownProductError(f"Unknown product ID '{pid}'.")
        sale = Sale(rec.get("sale_id"), pid, rec.get("quantity"), rec.get("sale_date"),
                    product.price, rec.get("discount_pct"))
        repo.add_sale(sale)
    return _process(path, "sales", SALE_COLUMNS, save, "Sales")
