from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

# =========================================================
# 1. CONFIGURATION
# =========================================================

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "ecommerce"

EXPECTED_COUNTS = {
    "users": 5_000,
    "products": 500,
    "campaigns": 50,
    "sessions": 8_000,
    "events": 30_000,
}

REQUIRED_COLUMNS = {
    "users": {
        "user_id",
        "email",
        "registration_date",
        "country",
        "device_preference",
        "acquisition_channel",
    },
    "products": {
        "product_id",
        "product_name",
        "category",
        "price",
        "brand",
    },
    "campaigns": {
        "campaign_id",
        "campaign_name",
        "campaign_type",
        "start_date",
        "end_date",
        "marketing_budget",
    },
    "sessions": {
        "session_id",
        "user_id",
        "campaign_id",
        "session_start",
        "session_end",
        "device_type",
        "traffic_source",
    },
    "events": {
        "event_id",
        "session_id",
        "product_id",
        "event_type",
        "event_timestamp",
        "event_value",
    },
}

EXPECTED_JOURNEYS = {
    ("page_view", "product_view"): 1_000,
    ("page_view", "product_view", "add_to_cart"): 2_000,
    (
        "page_view",
        "product_view",
        "add_to_cart",
        "checkout",
    ): 3_000,
    (
        "page_view",
        "product_view",
        "add_to_cart",
        "checkout",
        "purchase",
    ): 2_000,
}

errors: list[str] = []
checks_passed = 0


# =========================================================
# 2. VALIDATION HELPER
# =========================================================


def check(condition: bool, message: str) -> None:
    global checks_passed

    if condition:
        checks_passed += 1
        print(f"[PASS] {message}")
    else:
        errors.append(message)
        print(f"[FAIL] {message}")


# =========================================================
# 3. LOAD DATA
# =========================================================


def load_datasets() -> dict[str, pd.DataFrame]:
    datasets = {}

    for name in EXPECTED_COUNTS:
        path = DATA_DIR / f"{name}.csv"

        if not path.exists():
            raise FileNotFoundError(f"Missing dataset file: {path}")

        datasets[name] = pd.read_csv(path)

    return datasets


# =========================================================
# 4. COLUMN AND RECORD COUNT VALIDATION
# =========================================================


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
            f"{name}: expected {EXPECTED_COUNTS[name]:,}, found {len(dataframe):,}",
        )


# =========================================================
# 5. PRIMARY KEYS
# =========================================================


def validate_primary_keys(datasets: dict[str, pd.DataFrame]) -> None:

    primary_keys = {
        "users": "user_id",
        "products": "product_id",
        "campaigns": "campaign_id",
        "sessions": "session_id",
        "events": "event_id",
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


# =========================================================
# 6. FOREIGN KEYS
# =========================================================


def validate_foreign_keys(datasets: dict[str, pd.DataFrame]) -> None:

    users = set(datasets["users"]["user_id"])
    products = set(datasets["products"]["product_id"])
    campaigns = set(datasets["campaigns"]["campaign_id"])
    sessions = set(datasets["sessions"]["session_id"])

    session_data = datasets["sessions"]
    events = datasets["events"]

    check(
        session_data["user_id"].isin(users).all(),
        "Every session references an existing user",
    )

    campaign_sessions = session_data[session_data["campaign_id"].notna()]

    check(
        campaign_sessions["campaign_id"].isin(campaigns).all(),
        "Every non-null campaign reference is valid",
    )

    check(
        events["session_id"].isin(sessions).all(),
        "Every event references an existing session",
    )

    product_events = events[events["product_id"].notna()]

    check(
        product_events["product_id"].isin(products).all(),
        "Every non-null product reference is valid",
    )


# =========================================================
# 7. USER VALIDATION
# =========================================================


def validate_users(datasets: dict[str, pd.DataFrame]) -> None:

    users = datasets["users"]

    check(
        users["email"].notna().all(),
        "All users have an email address",
    )

    check(
        users["email"].is_unique,
        "User email addresses are unique",
    )

    valid_channels = {
        "organic_search",
        "paid_search",
        "social_media",
        "email",
        "direct",
        "referral",
    }

    check(
        users["acquisition_channel"].isin(valid_channels).all(),
        "All acquisition channels are valid",
    )

    check(
        users["device_preference"].isin({"mobile", "desktop", "tablet"}).all(),
        "All user device preferences are valid",
    )


# =========================================================
# 8. PRODUCT AND CAMPAIGN VALIDATION
# =========================================================


def validate_products_and_campaigns(datasets: dict[str, pd.DataFrame]) -> None:

    products = datasets["products"]
    campaigns = datasets["campaigns"]

    products["price"] = pd.to_numeric(products["price"], errors="coerce")

    campaigns["marketing_budget"] = pd.to_numeric(
        campaigns["marketing_budget"],
        errors="coerce",
    )

    check(
        products["price"].notna().all() and (products["price"] > 0).all(),
        "Product prices are valid and positive",
    )

    check(
        campaigns["marketing_budget"].notna().all()
        and (campaigns["marketing_budget"] > 0).all(),
        "Campaign budgets are valid and positive",
    )

    campaigns["start_date"] = pd.to_datetime(campaigns["start_date"], errors="coerce")

    campaigns["end_date"] = pd.to_datetime(campaigns["end_date"], errors="coerce")

    check(
        campaigns["start_date"].notna().all() and campaigns["end_date"].notna().all(),
        "Campaign dates are valid",
    )

    check(
        (campaigns["end_date"] >= campaigns["start_date"]).all(),
        "Campaign end dates are on or after start dates",
    )


# =========================================================
# 9. SESSION VALIDATION
# =========================================================


def validate_sessions(datasets: dict[str, pd.DataFrame]) -> None:

    sessions = datasets["sessions"].copy()
    users = datasets["users"].copy()
    campaigns = datasets["campaigns"].copy()

    sessions["session_start"] = pd.to_datetime(
        sessions["session_start"], errors="coerce"
    )

    sessions["session_end"] = pd.to_datetime(sessions["session_end"], errors="coerce")

    users["registration_date"] = pd.to_datetime(
        users["registration_date"], errors="coerce"
    )

    campaigns["start_date"] = pd.to_datetime(campaigns["start_date"], errors="coerce")

    campaigns["end_date"] = pd.to_datetime(campaigns["end_date"], errors="coerce")

    check(
        sessions["session_start"].notna().all()
        and sessions["session_end"].notna().all(),
        "Session timestamps are valid",
    )

    check(
        (sessions["session_end"] > sessions["session_start"]).all(),
        "Every session ends after it starts",
    )

    check(
        sessions["device_type"].isin({"mobile", "desktop", "tablet"}).all(),
        "All session device types are valid",
    )

    valid_sources = {
        "organic_search",
        "paid_search",
        "social_media",
        "email",
        "direct",
        "referral",
    }

    check(
        sessions["traffic_source"].isin(valid_sources).all(),
        "All session traffic sources are valid",
    )

    session_users = sessions.merge(
        users[["user_id", "registration_date"]],
        on="user_id",
        how="left",
        validate="many_to_one",
    )

    check(
        (
            session_users["session_start"].dt.normalize()
            >= session_users["registration_date"]
        ).all(),
        "Sessions occur on or after user registration",
    )

    campaign_sessions = sessions[sessions["campaign_id"].notna()].merge(
        campaigns[["campaign_id", "start_date", "end_date"]],
        on="campaign_id",
        how="left",
        validate="many_to_one",
    )

    check(
        (
            campaign_sessions["session_start"].dt.normalize()
            >= campaign_sessions["start_date"]
        ).all()
        and (
            campaign_sessions["session_start"].dt.normalize()
            <= campaign_sessions["end_date"]
        ).all(),
        "Campaign-attributed sessions occur during active campaigns",
    )

    check(
        sessions["session_id"].is_unique,
        "Each session has a unique identifier",
    )


# =========================================================
# 10. EVENT VALIDATION
# =========================================================


def validate_events(datasets: dict[str, pd.DataFrame]) -> None:

    events = datasets["events"].copy()
    sessions = datasets["sessions"].copy()
    products = datasets["products"].copy()

    events["event_timestamp"] = pd.to_datetime(
        events["event_timestamp"], errors="coerce"
    )

    sessions["session_start"] = pd.to_datetime(
        sessions["session_start"], errors="coerce"
    )

    sessions["session_end"] = pd.to_datetime(sessions["session_end"], errors="coerce")

    events["event_value"] = pd.to_numeric(events["event_value"], errors="coerce")

    valid_event_types = {
        "page_view",
        "product_view",
        "add_to_cart",
        "checkout",
        "purchase",
    }

    check(
        events["event_type"].isin(valid_event_types).all(),
        "All event types are valid",
    )

    check(
        events["event_timestamp"].notna().all(),
        "All event timestamps are valid",
    )

    page_views = events[events["event_type"] == "page_view"]

    non_page_views = events[events["event_type"] != "page_view"]

    check(
        page_views["product_id"].isna().all(),
        "Page views have no product reference",
    )

    check(
        non_page_views["product_id"].notna().all(),
        "All non-page-view events reference a product",
    )

    purchase_events = events[events["event_type"] == "purchase"]

    non_purchase_events = events[events["event_type"] != "purchase"]

    check(
        purchase_events["event_value"].notna().all(),
        "Purchase events have a monetary value",
    )

    check(
        non_purchase_events["event_value"].isna().all(),
        "Non-purchase events have no monetary value",
    )

    check(
        (purchase_events["event_value"] > 0).all(),
        "Purchase event values are positive",
    )

    # Compare purchase event values with the associated
    # product catalogue prices.

    purchase_prices = purchase_events.merge(
        products[["product_id", "price"]],
        on="product_id",
        how="left",
        validate="many_to_one",
    )

    purchase_prices["price"] = pd.to_numeric(purchase_prices["price"], errors="coerce")

    check(
        np.allclose(
            purchase_prices["event_value"].to_numpy(),
            purchase_prices["price"].to_numpy(),
            atol=0.001,
        ),
        "Purchase values match their product prices",
    )

    # Verify events occur within their associated sessions.

    event_sessions = events.merge(
        sessions[["session_id", "session_start", "session_end"]],
        on="session_id",
        how="left",
        validate="many_to_one",
    )

    check(
        (event_sessions["event_timestamp"] >= event_sessions["session_start"]).all()
        and (event_sessions["event_timestamp"] <= event_sessions["session_end"]).all(),
        "All events occur within their session boundaries",
    )

    # Verify event timestamps are chronological.

    chronological = (
        events.sort_values(["session_id", "event_timestamp", "event_id"])
        .groupby("session_id")["event_timestamp"]
        .apply(lambda values: values.is_monotonic_increasing)
    )

    check(
        chronological.all(),
        "Events are chronologically ordered within sessions",
    )

    # All events in a session must reference the same product
    # whenever a product is present.

    product_counts = (
        events.dropna(subset=["product_id"])
        .groupby("session_id")["product_id"]
        .nunique()
    )

    check(
        (product_counts <= 1).all(),
        "Each session journey references at most one product",
    )


# =========================================================
# 11. FUNNEL AND CONVERSION VALIDATION
# =========================================================


def validate_funnel(datasets: dict[str, pd.DataFrame]) -> None:

    events = datasets["events"].copy()
    sessions = datasets["sessions"]

    events = events.sort_values(["session_id", "event_timestamp", "event_id"])

    journeys = events.groupby("session_id")["event_type"].apply(tuple)

    journey_counts = journeys.value_counts().to_dict()

    for journey, expected_count in EXPECTED_JOURNEYS.items():
        actual_count = journey_counts.get(journey, 0)

        check(
            actual_count == expected_count,
            f"Journey {journey}: expected {expected_count:,}, found {actual_count:,}",
        )

    check(
        len(journeys) == len(sessions),
        "Every session contains an event journey",
    )

    converted_sessions = events.loc[
        events["event_type"] == "purchase",
        "session_id",
    ].nunique()

    conversion_rate = converted_sessions / len(sessions) * 100

    check(
        converted_sessions == 2_000,
        "Exactly 2,000 sessions contain a purchase",
    )

    check(
        np.isclose(conversion_rate, 25.0),
        f"Session conversion rate is 25.00% (actual: {conversion_rate:.2f}%)",
    )

    print(
        f"\nFunnel summary:"
        f"\n  Total sessions: {len(sessions):,}"
        f"\n  Converted sessions: {converted_sessions:,}"
        f"\n  Conversion rate: {conversion_rate:.2f}%"
    )


# =========================================================
# 12. MAIN
# =========================================================


def main() -> None:
    global checks_passed

    print("=" * 65)
    print("E-COMMERCE DATASET VALIDATION")
    print("=" * 65)

    try:
        datasets = load_datasets()

    except (
        FileNotFoundError,
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
    ) as exc:
        print(f"\n[ERROR] {exc}")
        sys.exit(1)

    validate_columns(datasets)

    if errors:
        print("\n[STOP] Required columns are missing.")
        sys.exit(1)

    validate_row_counts(datasets)
    validate_primary_keys(datasets)
    validate_foreign_keys(datasets)
    validate_users(datasets)
    validate_products_and_campaigns(datasets)
    validate_sessions(datasets)
    validate_events(datasets)
    validate_funnel(datasets)

    print("\n" + "=" * 65)
    print(f"Checks passed: {checks_passed}")
    print(f"Checks failed: {len(errors)}")

    if errors:
        print("\nValidation failed:")
        for error in errors:
            print(f"  - {error}")

        sys.exit(1)

    print("\nSUCCESS: E-commerce dataset passed all validation checks.")
    print("=" * 65)


if __name__ == "__main__":
    main()
