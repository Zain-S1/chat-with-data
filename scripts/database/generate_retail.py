from __future__ import annotations

from datetime import date, datetime, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

SEED = 42

N_CUSTOMERS = 5_000
N_PRODUCTS = 500
N_ORDERS = 10_000
N_ORDER_ITEMS = 24_000
N_PAYMENTS = 10_000

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "retail"

START_DATE = date(2024, 1, 1)
END_DATE = date(2026, 12, 1)

rng = np.random.default_rng(SEED)
fake = Faker("en_US")
Faker.seed(SEED)


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------


def money(cents: int) -> str:
    """Convert integer cents to a two-decimal monetary string."""
    return f"{cents / 100:.2f}"


def random_timestamp(start: date, end: date) -> datetime:
    """Generate a random timestamp between two dates."""
    start = min(start, end)

    days = (end - start).days
    selected_day = start + timedelta(days=int(rng.integers(0, days + 1)))

    seconds = int(rng.integers(0, 86_400))
    return datetime.combine(selected_day, time()) + timedelta(seconds=seconds)


# ---------------------------------------------------------
# 1. Customers
# ---------------------------------------------------------


def generate_customers() -> pd.DataFrame:
    rows = []

    cities_by_country = {
        "Saudi Arabia": ["Riyadh", "Jeddah", "Dammam", "Khobar"],
        "United Kingdom": ["London", "Manchester", "Birmingham", "Leeds"],
        "United States": ["New York", "Chicago", "Austin", "Seattle"],
        "United Arab Emirates": ["Dubai", "Abu Dhabi", "Sharjah"],
        "Germany": ["Berlin", "Munich", "Hamburg"],
    }

    countries = list(cities_by_country.keys())

    for customer_id in range(1, N_CUSTOMERS + 1):
        country = str(rng.choice(countries))
        city = str(rng.choice(cities_by_country[country]))

        registration_date = random_timestamp(date(2023, 1, 1), END_DATE).date()

        date_of_birth = fake.date_of_birth(minimum_age=18, maximum_age=75)

        rows.append(
            {
                "customer_id": customer_id,
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "email": f"customer{customer_id}@example.com",
                "gender": str(
                    rng.choice(
                        ["male", "female", "other", "prefer_not_to_say"],
                        p=[0.47, 0.47, 0.02, 0.04],
                    )
                ),
                "city": city,
                "country": country,
                "registration_date": registration_date.isoformat(),
                "date_of_birth": date_of_birth.isoformat(),
            }
        )

    return pd.DataFrame(rows)


# ---------------------------------------------------------
# 2. Products
# ---------------------------------------------------------


def generate_products() -> tuple[pd.DataFrame, dict]:
    categories = {
        "Electronics": ["Phone", "Laptop", "Headphones", "Tablet"],
        "Clothing": ["T-Shirt", "Jeans", "Jacket", "Shoes"],
        "Home": ["Lamp", "Chair", "Desk", "Cookware"],
        "Beauty": ["Skincare", "Perfume", "Haircare"],
        "Sports": ["Football", "Training Shoes", "Fitness Equipment"],
    }

    brands = [
        "Nova",
        "UrbanEdge",
        "PrimeTech",
        "EverFit",
        "HomeWorks",
        "PureLife",
        "Vertex",
    ]

    rows = []
    product_prices = {}

    for product_id in range(1, N_PRODUCTS + 1):
        category = str(rng.choice(list(categories.keys())))
        product_type = str(rng.choice(categories[category]))

        unit_price_cents = int(rng.integers(500, 150_000))
        cost_price_cents = int(unit_price_cents * rng.uniform(0.35, 0.80))

        product_prices[product_id] = unit_price_cents

        rows.append(
            {
                "product_id": product_id,
                "product_name": f"{rng.choice(brands)!s} {product_type} {product_id}",
                "category": category,
                "brand": str(rng.choice(brands)),
                "unit_price": money(unit_price_cents),
                "cost_price": money(cost_price_cents),
                "stock_quantity": int(rng.integers(0, 501)),
                "is_active": bool(rng.choice([True, False], p=[0.90, 0.10])),
            }
        )

    return pd.DataFrame(rows), product_prices


# ---------------------------------------------------------
# 3. Orders and Order Items
# ---------------------------------------------------------


def generate_orders_and_items(
    customers: pd.DataFrame, product_prices: dict
) -> tuple[pd.DataFrame, pd.DataFrame]:

    customer_ids = customers["customer_id"].to_numpy()
    registration_dates = pd.to_datetime(
        customers["registration_date"]
    ).dt.date.to_numpy()

    customer_countries = customers.set_index("customer_id")["country"].to_dict()

    customer_cities = customers.set_index("customer_id")["city"].to_dict()

    order_statuses = [
        "pending",
        "processing",
        "shipped",
        "delivered",
        "cancelled",
        "returned",
    ]

    status_probabilities = [0.08, 0.10, 0.15, 0.55, 0.08, 0.04]

    orders = []
    order_items = []

    product_ids = np.array(list(product_prices.keys()))

    # 4,000 orders with 3 items and 6,000 orders with 2 items.
    item_counts = np.array([3] * 4_000 + [2] * 6_000)
    rng.shuffle(item_counts)

    for order_id in range(1, N_ORDERS + 1):
        customer_index = int(rng.integers(0, N_CUSTOMERS))
        customer_id = int(customer_ids[customer_index])

        registration_date = registration_dates[customer_index]

        order_date = random_timestamp(registration_date, END_DATE)

        order_status = str(rng.choice(order_statuses, p=status_probabilities))

        number_of_items = int(item_counts[order_id - 1])

        selected_products = rng.choice(product_ids, size=number_of_items, replace=False)

        order_total_cents = 0

        for product_id_value in selected_products:
            product_id = int(product_id_value)
            base_price_cents = product_prices[product_id]

            quantity = int(rng.integers(1, 5))
            unit_price_cents = base_price_cents

            gross_cents = quantity * unit_price_cents

            discount_rate = float(
                rng.choice(
                    [0.00, 0.05, 0.10, 0.15, 0.20], p=[0.50, 0.15, 0.20, 0.10, 0.05]
                )
            )

            discount_cents = int(round(gross_cents * discount_rate))
            line_total_cents = gross_cents - discount_cents

            order_total_cents += line_total_cents

            order_items.append(
                {
                    "order_item_id": len(order_items) + 1,
                    "order_id": order_id,
                    "product_id": product_id,
                    "quantity": quantity,
                    "unit_price": money(unit_price_cents),
                    "discount_amount": money(discount_cents),
                }
            )

        orders.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "order_date": order_date.isoformat(sep=" "),
                "order_status": order_status,
                "total_amount": money(order_total_cents),
                "shipping_city": customer_cities[customer_id],
                "shipping_country": customer_countries[customer_id],
            }
        )

    return pd.DataFrame(orders), pd.DataFrame(order_items)


# ---------------------------------------------------------
# 4. Payments
# ---------------------------------------------------------


def generate_payments(orders: pd.DataFrame) -> pd.DataFrame:
    payment_methods = ["card", "cash", "bank_transfer", "digital_wallet"]

    payment_method_probabilities = [0.55, 0.15, 0.10, 0.20]

    payment_rows = []

    for row in orders.itertuples(index=False):
        order_date = datetime.fromisoformat(row.order_date)

        payment_date = order_date + timedelta(days=int(rng.integers(0, 4)))

        if row.order_status in ("delivered", "shipped", "processing"):
            payment_status = "completed"
        elif row.order_status == "pending":
            payment_status = "pending"
        elif row.order_status == "cancelled":
            payment_status = str(rng.choice(["failed", "refunded"], p=[0.65, 0.35]))
        else:
            payment_status = "refunded"

        payment_rows.append(
            {
                "payment_id": len(payment_rows) + 1,
                "order_id": row.order_id,
                "payment_date": payment_date.isoformat(sep=" "),
                "payment_method": str(
                    rng.choice(payment_methods, p=payment_method_probabilities)
                ),
                "payment_status": payment_status,
                "amount": row.total_amount,
            }
        )

    return pd.DataFrame(payment_rows)


# ---------------------------------------------------------
# 5. Export and basic validation
# ---------------------------------------------------------


def export_dataset(name: str, dataframe: pd.DataFrame) -> None:
    path = OUTPUT_DIR / f"{name}.csv"
    dataframe.to_csv(path, index=False)
    print(f"Created {path} ({len(dataframe):,} records)")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating Retail Analytics dataset...")

    customers = generate_customers()
    products, product_prices = generate_products()

    orders, order_items = generate_orders_and_items(customers, product_prices)

    payments = generate_payments(orders)

    datasets = {
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_items": order_items,
        "payments": payments,
    }

    expected_counts = {
        "customers": N_CUSTOMERS,
        "products": N_PRODUCTS,
        "orders": N_ORDERS,
        "order_items": N_ORDER_ITEMS,
        "payments": N_PAYMENTS,
    }

    for name, dataframe in datasets.items():
        if len(dataframe) != expected_counts[name]:
            raise ValueError(
                f"{name}: expected {expected_counts[name]}, got {len(dataframe)}"
            )

        export_dataset(name, dataframe)

    print("\nRetail dataset generated successfully.")
    print(f"Total records: {sum(map(len, datasets.values())):,}")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
