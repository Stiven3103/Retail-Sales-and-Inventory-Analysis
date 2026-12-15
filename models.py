"""Product and Sale classes plus all field validation rules."""
import math
import re
from datetime import datetime

ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,20}$")


class ValidationError(ValueError):
    """Raised when a record or field is missing or invalid."""


class UnknownProductError(ValidationError):
    """Raised when a sale refers to a product that does not exist."""


def _s(value):
    return "" if value is None else str(value).strip()


def clean_id(label, value):
    v = _s(value)
    if not v:
        raise ValidationError(f"{label} is missing.")
    if not ID_PATTERN.match(v):
        raise ValidationError(f"{label} '{v}' is invalid (use letters, digits, - or _ only, max 20 chars).")
    return v


def clean_text(label, value, required=True):
    v = _s(value)
    if required and not v:
        raise ValidationError(f"{label} cannot be blank.")
    return v


def clean_price(value):
    v = _s(value)
    if not v:
        raise ValidationError("Price is missing.")
    try:
        price = float(v)
    except ValueError:
        raise ValidationError(f"Price must be a number, got '{v}'.")
    if math.isnan(price) or math.isinf(price):
        raise ValidationError(f"Price must be a real number, got '{v}'.")
    if price <= 0:
        raise ValidationError(f"Price must be greater than 0, got {price:g}.")
    return round(price, 2)


def clean_int(label, value, minimum=0):
    v = _s(value)
    if not v:
        raise ValidationError(f"{label} is missing.")
    try:
        number = float(v)
        if not number.is_integer():
            raise ValueError
        number = int(number)
    except (ValueError, OverflowError):
        raise ValidationError(f"{label} must be a whole number, got '{v}'.")
    if number < minimum:
        raise ValidationError(f"{label} must be at least {minimum}, got {number}.")
    return number


def clean_date(value):
    v = _s(value)
    if not v:
        raise ValidationError("Date is missing.")
    try:
        return datetime.strptime(v, "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise ValidationError(f"Date '{v}' is invalid. Use a real date in YYYY-MM-DD format.")


def clean_discount(value):
    v = _s(value)
    if not v:
        return 0.0
    try:
        d = float(v)
    except ValueError:
        raise ValidationError(f"Discount must be a number, got '{v}'.")
    if not 0 <= d <= 100:
        raise ValidationError(f"Discount must be between 0 and 100, got {d:g}.")
    return d


class Product:
    def __init__(self, product_id, name, price, stock, category="", supplier=""):
        self.product_id = clean_id("Product ID", product_id)
        self.name = clean_text("Product name", name)
        self.price = clean_price(price)
        self.stock = clean_int("Stock", stock, 0)
        self.category = clean_text("Category", category, required=False) or "General"
        self.supplier = clean_text("Supplier", supplier, required=False)

    @classmethod
    def from_dict(cls, d):
        return cls(d.get("product_id"), d.get("name"), d.get("price"), d.get("stock"),
                   d.get("category"), d.get("supplier"))

    def __str__(self):
        return (f"{self.product_id:<6} {self.name:<26} {self.category:<14} "
                f"Rs.{self.price:>8.2f}  stock={self.stock:<4} supplier={self.supplier or '-'}")


class Sale:
    def __init__(self, sale_id, product_id, quantity, sale_date, unit_price, discount_pct=0):
        self.sale_id = clean_id("Sale ID", sale_id)
        self.product_id = clean_id("Product ID", product_id)
        self.quantity = clean_int("Quantity", quantity, 1)
        self.sale_date = clean_date(sale_date)
        self.unit_price = clean_price(unit_price)
        self.discount_pct = clean_discount(discount_pct)

    @property
    def revenue(self):
        return round(self.quantity * self.unit_price * (1 - self.discount_pct / 100), 2)
