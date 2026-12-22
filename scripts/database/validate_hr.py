from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

# =========================================================
# 1. CONFIGURATION
# =========================================================

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "hr"

EXPECTED_COUNTS = {
    "departments": 12,
    "employees": 2_000,
    "attendance": 20_000,
    "performance_reviews": 4_000,
    "leave_requests": 2_000,
    "salary_history": 3_000,
}

REQUIRED_COLUMNS = {
    "departments": {
        "department_id",
        "department_name",
        "location",
        "budget",
    },
    "employees": {
        "employee_id",
        "department_id",
        "first_name",
        "last_name",
        "gender",
        "job_title",
        "employment_type",
        "hire_date",
        "termination_date",
        "employment_status",
    },
    "attendance": {
        "attendance_id",
        "employee_id",
        "attendance_date",
        "check_in",
        "check_out",
        "attendance_status",
        "working_hours",
    },
    "performance_reviews": {
        "review_id",
        "employee_id",
        "review_date",
        "review_period",
        "performance_score",
        "reviewer_id",
        "comments",
    },
    "leave_requests": {
        "leave_id",
        "employee_id",
        "leave_type",
        "start_date",
        "end_date",
        "leave_status",
        "days_requested",
    },
    "salary_history": {
        "salary_record_id",
        "employee_id",
        "effective_from",
        "effective_to",
        "salary_amount",
        "currency",
    },
}

errors: list[str] = []
checks_passed = 0


# =========================================================
# 2. CHECK HELPER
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
# 4. COLUMN AND ROW COUNT VALIDATION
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
        "departments": "department_id",
        "employees": "employee_id",
        "attendance": "attendance_id",
        "performance_reviews": "review_id",
        "leave_requests": "leave_id",
        "salary_history": "salary_record_id",
    }

    for name, key in primary_keys.items():
        values = datasets[name][key]

        check(
            values.notna().all(),
            f"{name}.{key}: no NULL values",
        )

        check(
            values.is_unique,
            f"{name}.{key}: unique values",
        )


# =========================================================
# 6. FOREIGN KEYS
# =========================================================


def validate_foreign_keys(datasets: dict[str, pd.DataFrame]) -> None:

    department_ids = set(datasets["departments"]["department_id"])

    employee_ids = set(datasets["employees"]["employee_id"])

    employees = datasets["employees"]
    attendance = datasets["attendance"]
    reviews = datasets["performance_reviews"]
    leave_requests = datasets["leave_requests"]
    salary_history = datasets["salary_history"]

    check(
        employees["department_id"].isin(department_ids).all(),
        "Every employee references an existing department",
    )

    check(
        attendance["employee_id"].isin(employee_ids).all(),
        "Every attendance record references an existing employee",
    )

    check(
        reviews["employee_id"].isin(employee_ids).all(),
        "Every performance review references an existing employee",
    )

    check(
        reviews["reviewer_id"].isin(employee_ids).all(),
        "Every reviewer references an existing employee",
    )

    check(
        leave_requests["employee_id"].isin(employee_ids).all(),
        "Every leave request references an existing employee",
    )

    check(
        salary_history["employee_id"].isin(employee_ids).all(),
        "Every salary record references an existing employee",
    )


# =========================================================
# 7. DEPARTMENT VALIDATION
# =========================================================


def validate_departments(datasets: dict[str, pd.DataFrame]) -> None:

    departments = datasets["departments"]

    budgets = pd.to_numeric(
        departments["budget"],
        errors="coerce",
    )

    check(
        departments["department_name"].notna().all()
        and departments["department_name"].is_unique,
        "Department names are populated and unique",
    )

    check(
        departments["location"].notna().all(),
        "All departments have a location",
    )

    check(
        budgets.notna().all() and (budgets > 0).all(),
        "Department budgets are positive and valid",
    )


# =========================================================
# 8. EMPLOYEE VALIDATION
# =========================================================


def validate_employees(datasets: dict[str, pd.DataFrame]) -> None:

    employees = datasets["employees"].copy()

    employees["hire_date"] = pd.to_datetime(
        employees["hire_date"],
        errors="coerce",
    )

    employees["termination_date"] = pd.to_datetime(
        employees["termination_date"],
        errors="coerce",
    )

    check(
        employees["hire_date"].notna().all(),
        "All employee hire dates are valid",
    )

    check(
        employees["first_name"].notna().all() and employees["last_name"].notna().all(),
        "All employees have first and last names",
    )

    check(
        employees["gender"].isin({"male", "female", "other"}).all(),
        "Employee gender values are valid",
    )

    check(
        employees["employment_type"].isin({"full_time", "part_time", "contract"}).all(),
        "Employment types are valid",
    )

    check(
        employees["employment_status"].isin({"active", "terminated"}).all(),
        "Employment statuses are valid",
    )

    active = employees[employees["employment_status"] == "active"]

    terminated = employees[employees["employment_status"] == "terminated"]

    check(
        active["termination_date"].isna().all(),
        "Active employees have no termination date",
    )

    check(
        terminated["termination_date"].notna().all(),
        "Terminated employees have a termination date",
    )

    check(
        (terminated["termination_date"] >= terminated["hire_date"]).all(),
        "Employee termination dates are after hire dates",
    )

    check(
        len(active) == 1_800 and len(terminated) == 200,
        "Employment distribution is 1,800 active and 200 terminated",
    )


# =========================================================
# 9. ATTENDANCE VALIDATION
# =========================================================


def validate_attendance(datasets: dict[str, pd.DataFrame]) -> None:

    attendance = datasets["attendance"].copy()
    employees = datasets["employees"]

    attendance["attendance_date"] = pd.to_datetime(
        attendance["attendance_date"],
        errors="coerce",
    )

    attendance["working_hours"] = pd.to_numeric(
        attendance["working_hours"],
        errors="coerce",
    )

    check(
        attendance["attendance_date"].notna().all(),
        "Attendance dates are valid",
    )

    check(
        attendance["attendance_date"].between("2025-01-01", "2025-12-31").all(),
        "Attendance records fall within 2025",
    )

    check(
        not attendance.duplicated(["employee_id", "attendance_date"]).any(),
        "No duplicate attendance date per employee",
    )

    records_per_employee = attendance.groupby("employee_id").size()

    check(
        len(records_per_employee) == EXPECTED_COUNTS["employees"]
        and (records_per_employee == 10).all(),
        "Every employee has exactly 10 attendance records",
    )

    valid_statuses = {"present", "late", "absent", "remote", "half_day"}

    check(
        attendance["attendance_status"].isin(valid_statuses).all(),
        "Attendance statuses are valid",
    )

    check(
        attendance["working_hours"].notna().all()
        and attendance["working_hours"].between(0, 24).all(),
        "Working hours are valid",
    )

    absent = attendance[attendance["attendance_status"] == "absent"]

    non_absent = attendance[attendance["attendance_status"] != "absent"]

    check(
        absent["check_in"].isna().all()
        and absent["check_out"].isna().all()
        and (absent["working_hours"] == 0).all(),
        "Absent records have no check-in/out and zero hours",
    )

    check(
        non_absent["check_in"].notna().all() and non_absent["check_out"].notna().all(),
        "Non-absent records have check-in and check-out times",
    )

    check(
        (non_absent["working_hours"] > 0).all(),
        "Non-absent records have positive working hours",
    )

    check(
        non_absent["check_in"].astype(str).str.match(r"^\d{2}:\d{2}:\d{2}$").all()
        and non_absent["check_out"].astype(str).str.match(r"^\d{2}:\d{2}:\d{2}$").all(),
        "Attendance time values use valid HH:MM:SS format",
    )

    # Check that clock-out is after clock-in.
    check(
        (
            pd.to_timedelta(non_absent["check_out"].astype(str))
            > pd.to_timedelta(non_absent["check_in"].astype(str))
        ).all(),
        "Check-out times occur after check-in times",
    )

    # Attendance must occur during the employee's employment.
    attendance_employees = attendance.merge(
        employees[["employee_id", "hire_date", "termination_date"]],
        on="employee_id",
        how="left",
        validate="many_to_one",
    )

    attendance_employees["hire_date"] = pd.to_datetime(
        attendance_employees["hire_date"]
    )

    attendance_employees["termination_date"] = pd.to_datetime(
        attendance_employees["termination_date"]
    )

    within_employment = (
        attendance_employees["attendance_date"] >= attendance_employees["hire_date"]
    )

    termination_valid = attendance_employees["termination_date"].isna() | (
        attendance_employees["attendance_date"]
        <= attendance_employees["termination_date"]
    )

    check(
        (within_employment & termination_valid).all(),
        "Attendance dates fall within employee employment periods",
    )


# =========================================================
# 10. PERFORMANCE REVIEW VALIDATION
# =========================================================


def validate_performance_reviews(datasets: dict[str, pd.DataFrame]) -> None:

    reviews = datasets["performance_reviews"].copy()
    employees = datasets["employees"]

    reviews["review_date"] = pd.to_datetime(
        reviews["review_date"],
        errors="coerce",
    )

    reviews["performance_score"] = pd.to_numeric(
        reviews["performance_score"],
        errors="coerce",
    )

    check(
        reviews["review_date"].notna().all(),
        "Performance review dates are valid",
    )

    check(
        reviews["performance_score"].notna().all()
        and reviews["performance_score"].between(1, 5).all(),
        "Performance scores are between 1 and 5",
    )

    check(
        (reviews["employee_id"] != reviews["reviewer_id"]).all(),
        "Employees do not review themselves",
    )

    review_counts = reviews.groupby("employee_id").size()

    check(
        len(review_counts) == EXPECTED_COUNTS["employees"]
        and (review_counts == 2).all(),
        "Every employee has exactly two performance reviews",
    )

    check(
        not reviews.duplicated(["employee_id", "review_period"]).any(),
        "No duplicate review period per employee",
    )

    check(
        reviews["review_period"].isin({"2024-H1", "2025-H1"}).all(),
        "Review periods are valid",
    )

    expected_dates = {
        "2024-H1": pd.Timestamp("2024-06-30"),
        "2025-H1": pd.Timestamp("2025-06-30"),
    }

    check(
        all(
            row.review_date == expected_dates[row.review_period]
            for row in reviews.itertuples(index=False)
        ),
        "Review dates match their review periods",
    )

    review_employees = reviews.merge(
        employees[["employee_id", "hire_date", "termination_date"]],
        on="employee_id",
        how="left",
        validate="many_to_one",
    )

    review_employees["hire_date"] = pd.to_datetime(review_employees["hire_date"])

    review_employees["termination_date"] = pd.to_datetime(
        review_employees["termination_date"]
    )

    before_termination = review_employees["termination_date"].isna() | (
        review_employees["review_date"] <= review_employees["termination_date"]
    )

    check(
        (
            (review_employees["review_date"] >= review_employees["hire_date"])
            & before_termination
        ).all(),
        "Performance reviews fall within employment periods",
    )

    check(
        reviews["comments"].notna().all(),
        "All performance reviews have comments",
    )


# =========================================================
# 11. LEAVE REQUEST VALIDATION
# =========================================================


def validate_leave_requests(datasets: dict[str, pd.DataFrame]) -> None:

    leave = datasets["leave_requests"].copy()

    leave["start_date"] = pd.to_datetime(
        leave["start_date"],
        errors="coerce",
    )

    leave["end_date"] = pd.to_datetime(
        leave["end_date"],
        errors="coerce",
    )

    leave["days_requested"] = pd.to_numeric(
        leave["days_requested"],
        errors="coerce",
    )

    check(
        leave["start_date"].notna().all() and leave["end_date"].notna().all(),
        "Leave request dates are valid",
    )

    check(
        (leave["end_date"] >= leave["start_date"]).all(),
        "Leave end dates are on or after start dates",
    )

    calculated_days = (leave["end_date"] - leave["start_date"]).dt.days + 1

    check(
        (calculated_days == leave["days_requested"]).all(),
        "Requested leave days match inclusive date ranges",
    )

    check(
        leave["days_requested"].between(1, 5).all(),
        "Leave requests are between one and five days",
    )

    check(
        leave["leave_type"]
        .isin(
            {
                "annual",
                "sick",
                "unpaid",
                "emergency",
                "maternity",
                "paternity",
            }
        )
        .all(),
        "Leave types are valid",
    )

    check(
        leave["leave_status"]
        .isin(
            {
                "approved",
                "pending",
                "rejected",
            }
        )
        .all(),
        "Leave statuses are valid",
    )

    leave_counts = leave.groupby("employee_id").size()

    check(
        len(leave_counts) == EXPECTED_COUNTS["employees"] and (leave_counts == 1).all(),
        "Every employee has exactly one leave request",
    )

    check(
        leave["start_date"].between("2025-01-01", "2025-12-31").all()
        and leave["end_date"].between("2025-01-01", "2025-12-31").all(),
        "Leave requests fall within 2025",
    )


# =========================================================
# 12. SALARY HISTORY VALIDATION
# =========================================================


def validate_salary_history(datasets: dict[str, pd.DataFrame]) -> None:

    salaries = datasets["salary_history"].copy()
    employees = datasets["employees"].copy()

    salaries["effective_from"] = pd.to_datetime(
        salaries["effective_from"],
        errors="coerce",
    )

    salaries["effective_to"] = pd.to_datetime(
        salaries["effective_to"],
        errors="coerce",
    )

    salaries["salary_amount"] = pd.to_numeric(
        salaries["salary_amount"],
        errors="coerce",
    )

    employees["hire_date"] = pd.to_datetime(employees["hire_date"])

    employees["termination_date"] = pd.to_datetime(employees["termination_date"])

    check(
        salaries["effective_from"].notna().all(),
        "Salary effective-from dates are valid",
    )

    check(
        salaries["salary_amount"].notna().all()
        and (salaries["salary_amount"] > 0).all(),
        "Salary amounts are positive and valid",
    )

    check(
        salaries["currency"].eq("SAR").all(),
        "All salaries use SAR currency",
    )

    check(
        (
            salaries["effective_to"].isna()
            | (salaries["effective_to"] >= salaries["effective_from"])
        ).all(),
        "Salary effective-to dates are valid",
    )

    salary_counts = salaries.groupby("employee_id").size()

    check(
        len(salary_counts) == EXPECTED_COUNTS["employees"]
        and salary_counts.isin([1, 2]).all(),
        "Each employee has one or two salary records",
    )

    check(
        (salary_counts == 2).sum() == 1_000 and (salary_counts == 1).sum() == 1_000,
        "Salary history has 1,000 employees with two records and 1,000 with one",
    )

    salaries = salaries.sort_values(["employee_id", "effective_from"])

    overlap_found = False

    for employee_id, group in salaries.groupby("employee_id"):
        group = group.sort_values("effective_from")

        records = list(group.itertuples(index=False))

        for current, following in zip(
            records,
            records[1:],
        ):
            if (
                pd.isna(current.effective_to)
                or current.effective_to >= following.effective_from
            ):
                overlap_found = True
                break

    check(
        not overlap_found,
        "Salary periods do not overlap",
    )

    first_salary = (
        salaries.sort_values(["employee_id", "effective_from"])
        .groupby("employee_id")
        .first()
        .reset_index()
    )

    employee_hires = employees[["employee_id", "hire_date"]]

    first_salary = first_salary.merge(
        employee_hires,
        on="employee_id",
        how="left",
        validate="one_to_one",
    )

    check(
        (first_salary["effective_from"] == first_salary["hire_date"]).all(),
        "Initial salary records begin on employee hire dates",
    )

    # Validate salary periods against termination dates.
    salary_employees = salaries.merge(
        employees[["employee_id", "termination_date"]],
        on="employee_id",
        how="left",
        validate="many_to_one",
    )

    termination_valid = salary_employees["termination_date"].isna() | (
        salary_employees["effective_from"] <= salary_employees["termination_date"]
    )

    end_valid = (
        salary_employees["termination_date"].isna()
        | salary_employees["effective_to"].isna()
        | (salary_employees["effective_to"] <= salary_employees["termination_date"])
    )

    check(
        (termination_valid & end_valid).all(),
        "Salary periods do not extend beyond employment",
    )


# =========================================================
# 13. MAIN
# =========================================================


def main() -> None:
    print("=" * 65)
    print("HR ANALYTICS DATASET VALIDATION")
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
    validate_departments(datasets)
    validate_employees(datasets)
    validate_attendance(datasets)
    validate_performance_reviews(datasets)
    validate_leave_requests(datasets)
    validate_salary_history(datasets)

    print("\n" + "=" * 65)
    print(f"Checks passed: {checks_passed}")
    print(f"Checks failed: {len(errors)}")

    if errors:
        print("\nValidation failed:")

        for error in errors:
            print(f"  - {error}")

        sys.exit(1)

    print("\nSUCCESS: HR dataset passed all validation checks.")
    print("=" * 65)


if __name__ == "__main__":
    main()
