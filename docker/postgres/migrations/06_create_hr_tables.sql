
BEGIN;

CREATE TABLE hr.departments (
    department_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    department_name VARCHAR(150) NOT NULL UNIQUE,
    location VARCHAR(150) NOT NULL,
    budget NUMERIC(14,2) NOT NULL CHECK (budget >= 0)
);

CREATE TABLE hr.employees (
    employee_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    department_id BIGINT NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    gender VARCHAR(30),
    job_title VARCHAR(150) NOT NULL,
    employment_type VARCHAR(50) NOT NULL,
    hire_date DATE NOT NULL,
    termination_date DATE,
    employment_status VARCHAR(30) NOT NULL,

    CONSTRAINT fk_employees_department
        FOREIGN KEY (department_id)
        REFERENCES hr.departments(department_id),

    CONSTRAINT chk_employee_dates
        CHECK (
            termination_date IS NULL
            OR termination_date >= hire_date
        ),

    CONSTRAINT chk_employment_status
        CHECK (employment_status IN ('active', 'terminated'))
);

CREATE TABLE hr.attendance (
    attendance_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    employee_id BIGINT NOT NULL,
    attendance_date DATE NOT NULL,
    check_in TIME,
    check_out TIME,
    attendance_status VARCHAR(30) NOT NULL,
    working_hours NUMERIC(5,2) NOT NULL
        CHECK (working_hours >= 0),

    CONSTRAINT fk_attendance_employee
        FOREIGN KEY (employee_id)
        REFERENCES hr.employees(employee_id),

    CONSTRAINT chk_attendance_status
        CHECK (
            attendance_status IN (
                'present',
                'late',
                'absent',
                'remote',
                'half_day'
            )
        ),

    CONSTRAINT chk_attendance_times
        CHECK (
            (attendance_status = 'absent'
                AND check_in IS NULL
                AND check_out IS NULL)
            OR
            (attendance_status <> 'absent'
                AND check_in IS NOT NULL
                AND check_out IS NOT NULL
                AND check_out > check_in)
        ),

    CONSTRAINT uq_employee_attendance_date
        UNIQUE (employee_id, attendance_date)
);

CREATE TABLE hr.performance_reviews (
    review_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    employee_id BIGINT NOT NULL,
    review_date DATE NOT NULL,
    review_period VARCHAR(30) NOT NULL,
    performance_score NUMERIC(4,2) NOT NULL
        CHECK (performance_score BETWEEN 0 AND 5),
    reviewer_id BIGINT NOT NULL,
    comments TEXT,

    CONSTRAINT fk_reviews_employee
        FOREIGN KEY (employee_id)
        REFERENCES hr.employees(employee_id),

    CONSTRAINT fk_reviews_reviewer
        FOREIGN KEY (reviewer_id)
        REFERENCES hr.employees(employee_id),

    CONSTRAINT chk_reviewer_not_employee
        CHECK (reviewer_id <> employee_id)
);

CREATE TABLE hr.leave_requests (
    leave_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    employee_id BIGINT NOT NULL,
    leave_type VARCHAR(50) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    leave_status VARCHAR(30) NOT NULL,
    days_requested INTEGER NOT NULL CHECK (days_requested > 0),

    CONSTRAINT fk_leave_employee
        FOREIGN KEY (employee_id)
        REFERENCES hr.employees(employee_id),

    CONSTRAINT chk_leave_dates
        CHECK (end_date >= start_date),

    CONSTRAINT chk_leave_status
        CHECK (
            leave_status IN (
                'pending',
                'approved',
                'rejected',
                'cancelled'
            )
        )
);

CREATE TABLE hr.salary_history (
    salary_record_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    employee_id BIGINT NOT NULL,
    effective_from DATE NOT NULL,
    effective_to DATE,
    salary_amount NUMERIC(12,2) NOT NULL
        CHECK (salary_amount > 0),
    currency VARCHAR(3) NOT NULL,

    CONSTRAINT fk_salary_employee
        FOREIGN KEY (employee_id)
        REFERENCES hr.employees(employee_id),

    CONSTRAINT chk_salary_dates
        CHECK (
            effective_to IS NULL
            OR effective_to >= effective_from
        )
);

CREATE INDEX idx_employees_department_id
    ON hr.employees(department_id);

CREATE INDEX idx_employees_hire_date
    ON hr.employees(hire_date);

CREATE INDEX idx_attendance_employee_id
    ON hr.attendance(employee_id);

CREATE INDEX idx_attendance_date
    ON hr.attendance(attendance_date);

CREATE INDEX idx_reviews_employee_id
    ON hr.performance_reviews(employee_id);

CREATE INDEX idx_reviews_reviewer_id
    ON hr.performance_reviews(reviewer_id);

CREATE INDEX idx_reviews_date
    ON hr.performance_reviews(review_date);

CREATE INDEX idx_leave_employee_id
    ON hr.leave_requests(employee_id);

CREATE INDEX idx_salary_employee_id
    ON hr.salary_history(employee_id);

CREATE INDEX idx_salary_effective_from
    ON hr.salary_history(effective_from);

COMMIT;
