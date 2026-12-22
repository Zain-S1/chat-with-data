from __future__ import annotations

from datetime import date, datetime, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

# =========================================================
# 1. CONFIGURATION
# =========================================================

SEED = 42

N_USERS = 5_000
N_PRODUCTS = 500
N_CAMPAIGNS = 50
N_SESSIONS = 8_000
N_EVENTS = 30_000

START_DATE = date(2024, 1, 1)
END_DATE = date(2026, 12, 1)

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "ecommerce"

rng = np.random.default_rng(SEED)
fake = Faker("en_US")
Faker.seed(SEED)


# =========================================================
# 2. HELPER FUNCTIONS
# =========================================================


def random_timestamp(
    start: date,
    end: date,
) -> datetime:
    """Generate a random timestamp between two dates."""

    if start > end:
        raise ValueError(f"Invalid date range: {start} > {end}")

    days = (end - start).days

    selected_day = start + timedelta(days=int(rng.integers(0, days + 1)))

    seconds = int(rng.integers(0, 86_400))

    return datetime.combine(selected_day, time()) + timedelta(seconds=seconds)


def money(cents: int) -> str:
    """Convert integer cents to a two-decimal monetary value."""
    return f"{cents / 100:.2f}"


# =========================================================
# 3. USERS
# =========================================================


def generate_users() -> pd.DataFrame:
    countries = [
        "Saudi Arabia",
        "United Kingdom",
        "United States",
        "United Arab Emirates",
        "Germany",
        "Canada",
        "Australia",
        "India",
    ]

    acquisition_channels = [
        "organic_search",
        "paid_search",
        "social_media",
        "email",
        "direct",
        "referral",
    ]

    channel_probabilities = [0.25, 0.20, 0.20, 0.10, 0.15, 0.10]

    devices = ["mobile", "desktop", "tablet"]
    device_probabilities = [0.65, 0.28, 0.07]

    rows = []

    for user_id in range(1, N_USERS + 1):
        registration_date = random_timestamp(date(2023, 1, 1), END_DATE).date()

        rows.append(
            {
                "user_id": user_id,
                "email": f"user{user_id}@example.com",
                "registration_date": registration_date.isoformat(),
                "country": str(rng.choice(countries)),
                "device_preference": str(rng.choice(devices, p=device_probabilities)),
                "acquisition_channel": str(
                    rng.choice(acquisition_channels, p=channel_probabilities)
                ),
            }
        )

    return pd.DataFrame(rows)


# =========================================================
# 4. PRODUCTS
# =========================================================


def generate_products() -> tuple[pd.DataFrame, dict[int, int]]:
    categories = {
        "Electronics": ["Smartphone", "Laptop", "Headphones", "Tablet"],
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

        brand = str(rng.choice(brands))

        price_cents = int(rng.integers(500, 150_000))

        product_prices[product_id] = price_cents

        rows.append(
            {
                "product_id": product_id,
                "product_name": (f"{brand} {product_type} {product_id}"),
                "category": category,
                "price": money(price_cents),
                "brand": brand,
            }
        )

    return pd.DataFrame(rows), product_prices


# =========================================================
# 5. CAMPAIGNS
# =========================================================


def generate_campaigns() -> pd.DataFrame:
    campaign_types = [
        "search",
        "social",
        "email",
        "display",
        "affiliate",
    ]

    rows = []

    for campaign_id in range(1, N_CAMPAIGNS + 1):
        start = random_timestamp(date(2024, 1, 1), date(2026, 9, 1)).date()

        duration_days = int(rng.integers(14, 91))

        end = min(start + timedelta(days=duration_days), END_DATE)

        rows.append(
            {
                "campaign_id": campaign_id,
                "campaign_name": f"Campaign {campaign_id:03d}",
                "campaign_type": str(rng.choice(campaign_types)),
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "marketing_budget": money(int(rng.integers(100_000, 10_000_000))),
            }
        )

    return pd.DataFrame(rows)


# =========================================================
# 6. SESSIONS
# =========================================================


def generate_sessions(
    users: pd.DataFrame,
    campaigns: pd.DataFrame,
) -> tuple[pd.DataFrame, np.ndarray]:

    # Exactly 30,000 events across 8,000 sessions.
    #
    # Browsing:              1,000 x 2 =  2,000
    # Cart abandonment:      2,000 x 3 =  6,000
    # Checkout abandonment:  3,000 x 4 = 12,000
    # Completed purchase:    2,000 x 5 = 10,000
    #
    # Total: 30,000 events.

    journey_counts = np.array([2] * 1_000 + [3] * 2_000 + [4] * 3_000 + [5] * 2_000)

    rng.shuffle(journey_counts)

    campaign_records = campaigns.to_dict("records")

    users_by_id = users.set_index("user_id")

    sessions = []

    traffic_sources = [
        "organic_search",
        "paid_search",
        "social_media",
        "email",
        "direct",
        "referral",
    ]

    traffic_probabilities = [0.25, 0.20, 0.20, 0.10, 0.15, 0.10]

    devices = ["mobile", "desktop", "tablet"]
    device_probabilities = [0.65, 0.28, 0.07]

    for session_id in range(1, N_SESSIONS + 1):
        user_id = int(rng.integers(1, N_USERS + 1))

        user = users_by_id.loc[user_id]

        registration_date = date.fromisoformat(user["registration_date"])

        campaign_id = None

        # Campaigns must be active on the session date,
        # and the user must already be registered.

        eligible_campaigns = [
            campaign
            for campaign in campaign_records
            if (date.fromisoformat(campaign["end_date"]) >= registration_date)
        ]

        if eligible_campaigns and rng.random() < 0.40:
            campaign = eligible_campaigns[int(rng.integers(0, len(eligible_campaigns)))]

            campaign_id = int(campaign["campaign_id"])

            campaign_start = max(
                registration_date, date.fromisoformat(campaign["start_date"])
            )

            session_start = random_timestamp(
                campaign_start, date.fromisoformat(campaign["end_date"])
            )

        else:
            session_start = random_timestamp(registration_date, END_DATE)

        event_count = int(journey_counts[session_id - 1])

        # Events are separated by two minutes.
        # Ensure session_end occurs after the final event.

        minimum_duration = 2 * (event_count - 1) + 1

        duration_minutes = int(rng.integers(minimum_duration, 31))

        session_end = session_start + timedelta(minutes=duration_minutes)

        sessions.append(
            {
                "session_id": session_id,
                "user_id": user_id,
                "campaign_id": campaign_id,
                "session_start": session_start.isoformat(sep=" "),
                "session_end": session_end.isoformat(sep=" "),
                "device_type": str(rng.choice(devices, p=device_probabilities)),
                "traffic_source": str(
                    rng.choice(traffic_sources, p=traffic_probabilities)
                ),
            }
        )

    sessions_df = pd.DataFrame(sessions)

    # Keep campaign_id as a nullable integer instead of float64.
    sessions_df["campaign_id"] = sessions_df["campaign_id"].astype("Int64")

    return (
        sessions_df,
        journey_counts,
    )


# =========================================================
# 7. EVENTS
# =========================================================


def generate_events(
    sessions: pd.DataFrame,
    session_event_counts: np.ndarray,
    product_prices: dict[int, int],
) -> pd.DataFrame:

    product_ids = np.array(list(product_prices.keys()))

    events = []

    for session, event_count in zip(
        sessions.itertuples(index=False),
        session_event_counts,
    ):
        session_start = datetime.fromisoformat(session.session_start)

        # One product is associated with each journey.
        product_id = int(rng.choice(product_ids))

        price_cents = product_prices[product_id]

        journey = [
            "page_view",
            "product_view",
            "add_to_cart",
            "checkout",
            "purchase",
        ][: int(event_count)]

        for step, event_type in enumerate(journey):
            event_timestamp = session_start + timedelta(minutes=step * 2)

            event_value = None

            if event_type == "purchase":
                event_value = money(price_cents)

            events.append(
                {
                    "event_id": len(events) + 1,
                    "session_id": session.session_id,
                    "product_id": (product_id if event_type != "page_view" else None),
                    "event_type": event_type,
                    "event_timestamp": (event_timestamp.isoformat(sep=" ")),
                    "event_value": event_value,
                }
            )

    events_df = pd.DataFrame(events)

    # Preserve nullable integer IDs in the CSV.
    events_df["session_id"] = events_df["session_id"].astype("Int64")
    events_df["product_id"] = events_df["product_id"].astype("Int64")

    return events_df


# =========================================================
# 8. EXPORT
# =========================================================


def export_dataset(
    name: str,
    dataframe: pd.DataFrame,
) -> None:

    path = OUTPUT_DIR / f"{name}.csv"

    dataframe.to_csv(
        path,
        index=False,
    )

    print(f"Created {path.name} ({len(dataframe):,} records)")


# =========================================================
# 9. MAIN
# =========================================================


def main() -> None:
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("Generating E-commerce Analytics dataset...\n")

    users = generate_users()
    products, product_prices = generate_products()
    campaigns = generate_campaigns()
    sessions, session_event_counts = generate_sessions(
        users,
        campaigns,
    )
    events = generate_events(
        sessions,
        session_event_counts,
        product_prices,
    )

    datasets = {
        "users": users,
        "products": products,
        "campaigns": campaigns,
        "sessions": sessions,
        "events": events,
    }

    expected_counts = {
        "users": N_USERS,
        "products": N_PRODUCTS,
        "campaigns": N_CAMPAIGNS,
        "sessions": N_SESSIONS,
        "events": N_EVENTS,
    }

    for name, dataframe in datasets.items():
        if len(dataframe) != expected_counts[name]:
            raise ValueError(
                f"{name}: expected {expected_counts[name]:,}, got {len(dataframe):,}"
            )

    for name, dataframe in datasets.items():
        export_dataset(name, dataframe)

    total_records = sum(len(dataframe) for dataframe in datasets.values())

    print("\nE-commerce dataset generated successfully.")

    print(f"Total records: {total_records:,}")

    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
