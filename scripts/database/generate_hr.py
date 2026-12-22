from __future__ import annotations

from datetime import date, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

# =========================================================
# 1. CONFIGURATION
# =========================================================

SEED = 42

N_DEPARTMENTS = 12
N_EMPLOYEES = 2_000
N_ATTENDANCE = 20_000
N_REVIEWS = 4_000
N_LEAVE_REQUESTS = 2_000
N_SALARY_HISTORY = 3_000

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "hr"

HIRE_START = date(2020, 1, 1)
HIRE_END = date(2023, 12, 31)

ATTENDANCE_START = date(2025, 1, 1)
ATTENDANCE_END = date(2025, 12, 31)

TERMINATION_START = date(2026, 1, 1)
TERMINATION_END = date(2026, 12, 1)

rng = np.random.default_rng(SEED)
fake = Faker("en_US")
Faker.seed(SEED)


# =========================================================
# 2. HELPERS
# =========================================================


def random_date(start: date, end: date) -> date:
    """Generate a random date within an inclusive date range."""

    if start > end:
        raise ValueError(f"Invalid date range: {start} > {end}")

    days = (end - start).days

    return start + timedelta(days=int(rng.integers(0, days + 1)))


def random_time(
    start_hour: int,
    end_hour: int,
) -> str:
    """Generate a time string with hour and minute precision."""

    hour = int(rng.integers(start_hour, end_hour + 1))
    minute = int(rng.integers(0, 60))

    return time(hour, minute).isoformat()


def money(amount: float) -> str:
    return f"{amount:.2f}"


# =========================================================
# 3. DEPARTMENTS
# =========================================================


def generate_departments() -> pd.DataFrame:
    department_data = [
        ("Human Resources", "Riyadh"),
        ("Finance", "Riyadh"),
        ("Information Technology", "Riyadh"),
        ("Marketing", "Jeddah"),
        ("Sales", "Jeddah"),
        ("Operations", "Dammam"),
        ("Customer Service", "Riyadh"),
        ("Legal", "Riyadh"),
        ("Research and Development", "Dhahran"),
        ("Procurement", "Dammam"),
        ("Business Intelligence", "Riyadh"),
        ("Quality Assurance", "Jeddah"),
    ]

    rows = []

    for department_id, (name, location) in enumerate(department_data, start=1):
        rows.append(
            {
                "department_id": department_id,
                "department_name": name,
                "location": location,
                "budget": money(float(rng.integers(500_000, 10_000_000))),
            }
        )

    return pd.DataFrame(rows)


# =========================================================
# 4. EMPLOYEES
# =========================================================


def generate_employees(
    departments: pd.DataFrame,
) -> pd.DataFrame:

    job_titles = [
        "Data Analyst",
        "Software Engineer",
        "Business Analyst",
        "HR Specialist",
        "Accountant",
        "Marketing Specialist",
        "Sales Executive",
        "Operations Manager",
        "Project Manager",
        "Data Engineer",
        "Financial Analyst",
        "Quality Analyst",
        "IT Support Specialist",
        "Product Manager",
        "Department Manager",
    ]

    employment_types = [
        "full_time",
        "part_time",
        "contract",
    ]

    employment_type_probabilities = [0.75, 0.10, 0.15]

    rows = []

    for employee_id in range(1, N_EMPLOYEES + 1):
        hire_date = random_date(
            HIRE_START,
            HIRE_END,
        )

        # Exactly 10% terminated employees.
        is_terminated = employee_id > int(N_EMPLOYEES * 0.90)

        termination_date = (
            random_date(
                TERMINATION_START,
                TERMINATION_END,
            )
            if is_terminated
            else None
        )

        rows.append(
            {
                "employee_id": employee_id,
                "department_id": int(rng.choice(departments["department_id"])),
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "gender": str(
                    rng.choice(
                        ["male", "female", "other"],
                        p=[0.48, 0.48, 0.04],
                    )
                ),
                "job_title": str(rng.choice(job_titles)),
                "employment_type": str(
                    rng.choice(
                        employment_types,
                        p=employment_type_probabilities,
                    )
                ),
                "hire_date": hire_date.isoformat(),
                "termination_date": (
                    termination_date.isoformat() if termination_date else None
                ),
                "employment_status": ("terminated" if is_terminated else "active"),
            }
        )

    return pd.DataFrame(rows)


# =========================================================
# 5. ATTENDANCE
# =========================================================


def generate_attendance(
    employees: pd.DataFrame,
) -> pd.DataFrame:

    working_dates = pd.bdate_range(
        start=ATTENDANCE_START,
        end=ATTENDANCE_END,
    ).to_numpy()

    # Select 10 distinct working dates independently
    # for each employee.
    selected_dates = np.stack(
        [
            rng.choice(
                working_dates,
                size=10,
                replace=False,
            )
            for _ in range(N_EMPLOYEES)
        ]
    )

    selected_dates.sort(axis=1)

    attendance_statuses = [
        "present",
        "late",
        "absent",
        "remote",
        "half_day",
    ]

    status_probabilities = [0.65, 0.12, 0.05, 0.13, 0.05]

    rows = []
    attendance_id = 1

    for employee_index, employee in enumerate(employees.itertuples(index=False)):
        for attendance_date_value in selected_dates[employee_index]:
            attendance_date = pd.Timestamp(attendance_date_value).date()

            status = str(
                rng.choice(
                    attendance_statuses,
                    p=status_probabilities,
                )
            )

            check_in = None
            check_out = None
            working_hours = 0.0

            if status == "present":
                check_in = random_time(7, 9)
                check_out = random_time(16, 18)
                working_hours = round(float(rng.uniform(7.5, 9.0)), 2)

            elif status == "late":
                check_in = random_time(9, 11)
                check_out = random_time(16, 18)
                working_hours = round(float(rng.uniform(6.0, 8.0)), 2)

            elif status == "remote":
                check_in = random_time(7, 9)
                check_out = random_time(16, 18)
                working_hours = round(float(rng.uniform(7.0, 9.0)), 2)

            elif status == "half_day":
                check_in = random_time(7, 9)
                check_out = random_time(12, 14)
                working_hours = round(float(rng.uniform(3.5, 4.5)), 2)

            rows.append(
                {
                    "attendance_id": attendance_id,
                    "employee_id": employee.employee_id,
                    "attendance_date": attendance_date.isoformat(),
                    "check_in": check_in,
                    "check_out": check_out,
                    "attendance_status": status,
                    "working_hours": working_hours,
                }
            )

            attendance_id += 1

    return pd.DataFrame(rows)


# =========================================================
# 6. PERFORMANCE REVIEWS
# =========================================================


def generate_performance_reviews(
    employees: pd.DataFrame,
) -> pd.DataFrame:

    employee_ids = employees["employee_id"].to_numpy()

    rows = []
    review_id = 1

    review_periods = [
        (date(2024, 6, 30), "2024-H1"),
        (date(2025, 6, 30), "2025-H1"),
    ]

    for employee in employees.itertuples(index=False):
        for review_date, review_period in review_periods:
            possible_reviewers = employee_ids[employee_ids != employee.employee_id]

            reviewer_id = int(rng.choice(possible_reviewers))

            rows.append(
                {
                    "review_id": review_id,
                    "employee_id": employee.employee_id,
                    "review_date": review_date.isoformat(),
                    "review_period": review_period,
                    "performance_score": round(float(rng.uniform(1.0, 5.0)), 2),
                    "reviewer_id": reviewer_id,
                    "comments": fake.sentence(nb_words=10),
                }
            )

            review_id += 1

    return pd.DataFrame(rows)


# =========================================================
# 7. LEAVE REQUESTS
# =========================================================


def generate_leave_requests(
    employees: pd.DataFrame,
) -> pd.DataFrame:

    leave_types = [
        "annual",
        "sick",
        "unpaid",
        "emergency",
        "maternity",
        "paternity",
    ]

    leave_type_probabilities = [0.55, 0.20, 0.05, 0.10, 0.05, 0.05]

    leave_statuses = [
        "approved",
        "pending",
        "rejected",
    ]

    leave_status_probabilities = [0.75, 0.15, 0.10]

    rows = []

    for leave_id, employee in enumerate(
        employees.itertuples(index=False),
        start=1,
    ):
        start_date = random_date(
            ATTENDANCE_START,
            date(2025, 12, 20),
        )

        days_requested = int(rng.integers(1, 6))

        end_date = start_date + timedelta(days=days_requested - 1)

        rows.append(
            {
                "leave_id": leave_id,
                "employee_id": employee.employee_id,
                "leave_type": str(
                    rng.choice(
                        leave_types,
                        p=leave_type_probabilities,
                    )
                ),
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "leave_status": str(
                    rng.choice(
                        leave_statuses,
                        p=leave_status_probabilities,
                    )
                ),
                "days_requested": days_requested,
            }
        )

    return pd.DataFrame(rows)


# =========================================================
# 8. SALARY HISTORY
# =========================================================


def generate_salary_history(
    employees: pd.DataFrame,
) -> pd.DataFrame:

    rows = []
    salary_record_id = 1

    increment_employee_ids = set(range(1, 1_001))

    for employee in employees.itertuples(index=False):
        hire_date = date.fromisoformat(employee.hire_date)

        termination_date = (
            date.fromisoformat(employee.termination_date)
            if pd.notna(employee.termination_date)
            else None
        )

        initial_salary = round(
            float(rng.integers(4_000, 25_001)),
            2,
        )

        has_increment = employee.employee_id in increment_employee_ids

        initial_effective_to = date(2024, 12, 31) if has_increment else termination_date

        rows.append(
            {
                "salary_record_id": salary_record_id,
                "employee_id": employee.employee_id,
                "effective_from": hire_date.isoformat(),
                "effective_to": (
                    initial_effective_to.isoformat() if initial_effective_to else None
                ),
                "salary_amount": money(initial_salary),
                "currency": "SAR",
            }
        )

        salary_record_id += 1

        if has_increment:
            new_salary = round(
                initial_salary * float(rng.uniform(1.03, 1.12)),
                2,
            )

            rows.append(
                {
                    "salary_record_id": salary_record_id,
                    "employee_id": employee.employee_id,
                    "effective_from": "2025-01-01",
                    "effective_to": (
                        termination_date.isoformat() if termination_date else None
                    ),
                    "salary_amount": money(new_salary),
                    "currency": "SAR",
                }
            )

            salary_record_id += 1

    return pd.DataFrame(rows)


# =========================================================
# 9. EXPORT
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
# 10. MAIN
# =========================================================


def main() -> None:
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("Generating HR Analytics dataset...\n")

    departments = generate_departments()
    employees = generate_employees(departments)
    attendance = generate_attendance(employees)
    performance_reviews = generate_performance_reviews(employees)
    leave_requests = generate_leave_requests(employees)
    salary_history = generate_salary_history(employees)

    datasets = {
        "departments": departments,
        "employees": employees,
        "attendance": attendance,
        "performance_reviews": performance_reviews,
        "leave_requests": leave_requests,
        "salary_history": salary_history,
    }

    expected_counts = {
        "departments": N_DEPARTMENTS,
        "employees": N_EMPLOYEES,
        "attendance": N_ATTENDANCE,
        "performance_reviews": N_REVIEWS,
        "leave_requests": N_LEAVE_REQUESTS,
        "salary_history": N_SALARY_HISTORY,
    }

    # Validate record counts before exporting.
    for name, dataframe in datasets.items():
        if len(dataframe) != expected_counts[name]:
            raise ValueError(
                f"{name}: expected {expected_counts[name]:,}, got {len(dataframe):,}"
            )

    for name, dataframe in datasets.items():
        export_dataset(name, dataframe)

    total_records = sum(len(dataframe) for dataframe in datasets.values())

    print("\nHR Analytics dataset generated successfully.")
    print(f"Total records: {total_records:,}")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
