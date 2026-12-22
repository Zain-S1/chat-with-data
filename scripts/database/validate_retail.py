from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "retail"

EXPECTED_COUNTS = {
    "customers": 5_000,
    "products": 500,
    "orders": 10_000,
    "order_items": 24_000,
    "payments": 10_000,
}

REQUIRED_COLUMNS = {
    "customers": {
        "customer_id",
        "first_name",
        "last_name",
        "email",
        "gender",
        "city",
        "country",
        "registration_date",
        "date_of_birth",
    },
    "products": {
        "product_id",
        "product_name",
        "category",
        "brand",
        "unit_price",
        "cost_price",
        "stock_quantity",
        "is_active",
    },
    "orders": {
        "order_id",
        "customer_id",
        "order_date",
        "order_status",
        "total_amount",
        "shipping_city",
        "shipping_country",
    },
    "order_items": {
        "order_item_id",
        "order_id",
        "product_id",
        "quantity",
        "unit_price",
        "discount_amount",
    },
    "payments": {
        "payment_id",
        "order_id",
        "payment_date",
        "payment_method",
        "payment_status",
        "amount",
    },
}

errors: list[str] = []
checks_passed = 0


def check(condition: bool, message: str) -> None:
    global checks_passed

    if condition:
        checks_passed += 1
        print(f"[PASS] {message}")
    else:
        errors.append(message)
        print(f"[FAIL] {message}")


def load_datasets() -> dict[str, pd.DataFrame]:
    datasets = {}

    for name in EXPECTED_COUNTS:
        path = DATA_DIR / f"{name}.csv"

        if not path.exists():
            raise FileNotFoundError(f"Missing file: {path}")

        datasets[name] = pd.read_csv(path)

    return datasets


def validate_columns(datasets: dict[str, pd.DataFrame]) -> None:
    for name, dataframe in datasets.items():
        missing = REQUIRED_COLUMNS[name] - set(dataframe.columns)
        check(
            not missing,
            f"{name}: required columns present"
            + (f" (missing: {sorted(missing)})" if missing else ""),
        )


def validate_row_counts(datasets: dict[str, pd.DataFrame]) -> None:
    for name, dataframe in datasets.items():
        check(
            len(dataframe) == EXPECTED_COUNTS[name],
            f"{name}: expected {EXPECTED_COUNTS[name]:,} rows, "
            f"found {len(dataframe):,}",
        )


def validate_primary_keys(datasets: dict[str, pd.DataFrame]) -> None:
    primary_keys = {
        "customers": "customer_id",
        "products": "product_id",
        "orders": "order_id",
        "order_items": "order_item_id",
        "payments": "payment_id",
    }

    for name, key in primary_keys.items():
        series = datasets[name][key]

        check(
            series.notna().all(),
            f"{name}.{key}: no NULL values",
        )
        check(
            series.is_unique,
            f"{name}.{key}: unique values",
        )


def validate_foreign_keys(datasets: dict[str, pd.DataFrame]) -> None:
    customers = set(datasets["customers"]["customer_id"])
    products = set(datasets["products"]["product_id"])
    orders = set(datasets["orders"]["order_id"])

    check(
        datasets["orders"]["customer_id"].isin(customers).all(),
        "Every order references an existing customer",
    )

    check(
        datasets["order_items"]["order_id"].isin(orders).all(),
        "Every order item references an existing order",
    )

    check(
        datasets["order_items"]["product_id"].isin(products).all(),
        "Every order item references an existing product",
    )

    check(
        datasets["payments"]["order_id"].isin(orders).all(),
        "Every payment references an existing order",
    )


def validate_order_items(datasets: dict[str, pd.DataFrame]) -> None:
    items = datasets["order_items"]

    item_counts = items.groupby("order_id").size()

    check(
        len(item_counts) == EXPECTED_COUNTS["orders"],
        "Every order has at least one order item",
    )

    check(
        item_counts.isin([2, 3]).all(),
        "Every order contains exactly two or three items",
    )

    check(
        not items.duplicated(["order_id", "product_id"]).any(),
        "No duplicate product within the same order",
    )

    check(
        (items["quantity"] > 0).all(),
        "All item quantities are positive",
    )

    check(
        (items["unit_price"] >= 0).all(),
        "All order-item prices are non-negative",
    )

    check(
        (items["discount_amount"] >= 0).all(),
        "All discounts are non-negative",
    )

    gross = items["quantity"] * items["unit_price"]

    check(
        (items["discount_amount"] <= gross + 0.001).all(),
        "No discount exceeds the gross item amount",
    )

    check(
        (gross - items["discount_amount"] >= -0.001).all(),
        "No order item has a negative line total",
    )


def validate_order_totals(datasets: dict[str, pd.DataFrame]) -> None:
    orders = datasets["orders"].copy()
    items = datasets["order_items"].copy()

    items["line_total"] = (
        items["quantity"] * items["unit_price"] - items["discount_amount"]
    )

    calculated_totals = items.groupby("order_id")["line_total"].sum().round(2)

    stored_totals = orders.set_index("order_id")["total_amount"].sort_index().round(2)

    calculated_totals = calculated_totals.reindex(stored_totals.index)

    check(
        calculated_totals.notna().all(),
        "Every order has a calculated item total",
    )

    check(
        calculated_totals.equals(stored_totals),
        "Stored order totals match the sum of order items",
    )


def validate_payments(datasets: dict[str, pd.DataFrame]) -> None:
    payments = datasets["payments"]
    orders = datasets["orders"]

    check(
        len(payments) == len(orders)
        and payments["order_id"].is_unique
        and set(payments["order_id"]) == set(orders["order_id"]),
        "Exactly one payment record exists per order",
    )

    amounts = payments.merge(
        orders[["order_id", "total_amount"]],
        on="order_id",
        how="left",
        validate="one_to_one",
    )

    check(
        (amounts["amount"].round(2) == amounts["total_amount"].round(2)).all(),
        "Payment amounts match their order totals",
    )

    check(
        (payments["amount"] >= 0).all(),
        "Payment amounts are non-negative",
    )


def validate_dates(datasets: dict[str, pd.DataFrame]) -> None:
    customers = datasets["customers"].copy()
    orders = datasets["orders"].copy()
    payments = datasets["payments"].copy()

    customers["registration_date"] = pd.to_datetime(
        customers["registration_date"], errors="coerce"
    )
    orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce")
    payments["payment_date"] = pd.to_datetime(payments["payment_date"], errors="coerce")

    check(
        customers["registration_date"].notna().all(),
        "Customer registration dates are valid",
    )

    check(
        orders["order_date"].notna().all(),
        "Order dates are valid",
    )

    check(
        payments["payment_date"].notna().all(),
        "Payment dates are valid",
    )

    order_customers = orders.merge(
        customers[["customer_id", "registration_date"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
    )

    check(
        (order_customers["order_date"] >= order_customers["registration_date"]).all(),
        "Orders occur on or after customer registration",
    )

    payment_orders = payments.merge(
        orders[["order_id", "order_date"]],
        on="order_id",
        how="left",
        validate="one_to_one",
    )

    check(
        (payment_orders["payment_date"] >= payment_orders["order_date"]).all(),
        "Payments occur on or after their order dates",
    )


def validate_products(datasets: dict[str, pd.DataFrame]) -> None:
    products = datasets["products"]

    check(
        (products["unit_price"] >= 0).all(),
        "Product selling prices are non-negative",
    )

    check(
        (products["cost_price"] >= 0).all(),
        "Product cost prices are non-negative",
    )

    check(
        (products["stock_quantity"] >= 0).all(),
        "Product stock quantities are non-negative",
    )


def main() -> None:
    print("=" * 60)
    print("RETAIL DATASET VALIDATION")
    print("=" * 60)

    try:
        datasets = load_datasets()
    except (FileNotFoundError, pd.errors.EmptyDataError) as exc:
        print(f"[ERROR] {exc}")
        sys.exit(1)

    validate_columns(datasets)

    if errors:
        print("\n[STOP] Required columns are missing.")
        sys.exit(1)

    validate_row_counts(datasets)
    validate_primary_keys(datasets)
    validate_foreign_keys(datasets)
    validate_products(datasets)
    validate_order_items(datasets)
    validate_order_totals(datasets)
    validate_payments(datasets)
    validate_dates(datasets)

    print("\n" + "=" * 60)
    print(f"Checks passed: {checks_passed}")
    print(f"Checks failed: {len(errors)}")

    if errors:
        print("\nValidation failed:")
        for error in errors:
            print(f"- {error}")
        sys.exit(1)

    print("\nSUCCESS: Retail dataset passed all validation checks.")
    print("=" * 60)


if __name__ == "__main__":
    main()
