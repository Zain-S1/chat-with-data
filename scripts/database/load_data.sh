
#!/usr/bin/env bash

set -Eeuo pipefail

# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DATA_DIR="$PROJECT_ROOT/data/raw"
LOAD_DIR="/tmp/chat-with-data-load"
DATABASE="${POSTGRES_DB:-chat_with_data}"
DB_USER="chat_admin"

# Load local environment variables.
if [[ -f "$PROJECT_ROOT/.env" ]]; then
    set -a
    source "$PROJECT_ROOT/.env"
    set +a
fi

if [[ -z "${CHAT_ADMIN_PASSWORD:-}" ]]; then
    echo "ERROR: CHAT_ADMIN_PASSWORD is missing from .env"
    exit 1
fi

# --------------------------------------------------
# Verify all CSV files exist
# --------------------------------------------------

FILES=(
    retail/customers.csv
    retail/products.csv
    retail/orders.csv
    retail/order_items.csv
    retail/payments.csv
    ecommerce/users.csv
    ecommerce/products.csv
    ecommerce/campaigns.csv
    ecommerce/sessions.csv
    ecommerce/events.csv
    hr/departments.csv
    hr/employees.csv
    hr/attendance.csv
    hr/performance_reviews.csv
    hr/leave_requests.csv
    hr/salary_history.csv
)

for file in "${FILES[@]}"; do
    if [[ ! -f "$DATA_DIR/$file" ]]; then
        echo "ERROR: Missing CSV: $DATA_DIR/$file"
        exit 1
    fi
done

echo "All 16 CSV files found."

# --------------------------------------------------
# Identify PostgreSQL container
# --------------------------------------------------

CONTAINER_ID="$(docker compose ps -q postgres)"

if [[ -z "$CONTAINER_ID" ]]; then
    echo "ERROR: PostgreSQL container is not running."
    exit 1
fi

# --------------------------------------------------
# Copy CSV files into PostgreSQL container
# --------------------------------------------------

echo "Copying CSV files into PostgreSQL container..."

docker compose exec -T postgres \
    mkdir -p "$LOAD_DIR/retail" "$LOAD_DIR/ecommerce" "$LOAD_DIR/hr"

docker cp "$DATA_DIR/." "$CONTAINER_ID:$LOAD_DIR/"

echo "CSV transfer completed."

# --------------------------------------------------
# Generate transactional SQL loading script
# --------------------------------------------------

SQL_FILE="$(mktemp)"

trap 'rm -f "$SQL_FILE"' EXIT

cat > "$SQL_FILE" <<'SQL'

\set ON_ERROR_STOP on

BEGIN;

-- --------------------------------------------------
-- Preflight: refuse to load into non-empty tables
-- --------------------------------------------------

DO $$
DECLARE
    r RECORD;
    row_count BIGINT;
BEGIN
    FOR r IN
        SELECT *
        FROM (VALUES
            ('retail', 'customers'),
            ('retail', 'products'),
            ('retail', 'orders'),
            ('retail', 'order_items'),
            ('retail', 'payments'),
            ('ecommerce', 'users'),
            ('ecommerce', 'products'),
            ('ecommerce', 'campaigns'),
            ('ecommerce', 'sessions'),
            ('ecommerce', 'events'),
            ('hr', 'departments'),
            ('hr', 'employees'),
            ('hr', 'attendance'),
            ('hr', 'performance_reviews'),
            ('hr', 'leave_requests'),
            ('hr', 'salary_history')
        ) AS t(schema_name, table_name)
    LOOP
        EXECUTE format(
            'SELECT COUNT(*) FROM %I.%I',
            r.schema_name,
            r.table_name
        ) INTO row_count;

        IF row_count > 0 THEN
            RAISE EXCEPTION
                'Table %.% is not empty. Aborting load.',
                r.schema_name,
                r.table_name;
        END IF;
    END LOOP;
END $$;

-- --------------------------------------------------
-- RETAIL
-- --------------------------------------------------

\echo 'Loading Retail customers...'

\copy retail.customers (customer_id, first_name, last_name, email, gender, city, country, registration_date, date_of_birth) FROM '/tmp/chat-with-data-load/retail/customers.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading Retail products...'

\copy retail.products (product_id, product_name, category, brand, unit_price, cost_price, stock_quantity, is_active) FROM '/tmp/chat-with-data-load/retail/products.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading Retail orders...'

\copy retail.orders (order_id, customer_id, order_date, order_status, total_amount, shipping_city, shipping_country) FROM '/tmp/chat-with-data-load/retail/orders.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading Retail order items...'

\copy retail.order_items (order_item_id, order_id, product_id, quantity, unit_price, discount_amount) FROM '/tmp/chat-with-data-load/retail/order_items.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading Retail payments...'

\copy retail.payments (payment_id, order_id, payment_date, payment_method, payment_status, amount) FROM '/tmp/chat-with-data-load/retail/payments.csv' WITH (FORMAT csv, HEADER true)

-- --------------------------------------------------
-- E-COMMERCE
-- --------------------------------------------------

\echo 'Loading E-commerce users...'

\copy ecommerce.users (user_id, email, registration_date, country, device_preference, acquisition_channel) FROM '/tmp/chat-with-data-load/ecommerce/users.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading E-commerce products...'

\copy ecommerce.products (product_id, product_name, category, price, brand) FROM '/tmp/chat-with-data-load/ecommerce/products.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading E-commerce campaigns...'

\copy ecommerce.campaigns (campaign_id, campaign_name, campaign_type, start_date, end_date, marketing_budget) FROM '/tmp/chat-with-data-load/ecommerce/campaigns.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading E-commerce sessions...'

\copy ecommerce.sessions (session_id, user_id, campaign_id, session_start, session_end, device_type, traffic_source) FROM '/tmp/chat-with-data-load/ecommerce/sessions.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading E-commerce events...'

\copy ecommerce.events (event_id, session_id, product_id, event_type, event_timestamp, event_value) FROM '/tmp/chat-with-data-load/ecommerce/events.csv' WITH (FORMAT csv, HEADER true)

-- --------------------------------------------------
-- HR
-- --------------------------------------------------

\echo 'Loading HR departments...'

\copy hr.departments (department_id, department_name, location, budget) FROM '/tmp/chat-with-data-load/hr/departments.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading HR employees...'

\copy hr.employees (employee_id, department_id, first_name, last_name, gender, job_title, employment_type, hire_date, termination_date, employment_status) FROM '/tmp/chat-with-data-load/hr/employees.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading HR attendance...'

\copy hr.attendance (attendance_id, employee_id, attendance_date, check_in, check_out, attendance_status, working_hours) FROM '/tmp/chat-with-data-load/hr/attendance.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading HR performance reviews...'

\copy hr.performance_reviews (review_id, employee_id, review_date, review_period, performance_score, reviewer_id, comments) FROM '/tmp/chat-with-data-load/hr/performance_reviews.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading HR leave requests...'

\copy hr.leave_requests (leave_id, employee_id, leave_type, start_date, end_date, leave_status, days_requested) FROM '/tmp/chat-with-data-load/hr/leave_requests.csv' WITH (FORMAT csv, HEADER true)

\echo 'Loading HR salary history...'

\copy hr.salary_history (salary_record_id, employee_id, effective_from, effective_to, salary_amount, currency) FROM '/tmp/chat-with-data-load/hr/salary_history.csv' WITH (FORMAT csv, HEADER true)

-- --------------------------------------------------
-- Verify expected row counts before committing
-- --------------------------------------------------

DO $$
DECLARE
    r RECORD;
    actual_count BIGINT;
BEGIN
    FOR r IN
        SELECT *
        FROM (VALUES
            ('retail', 'customers', 5000::BIGINT),
            ('retail', 'products', 500::BIGINT),
            ('retail', 'orders', 10000::BIGINT),
            ('retail', 'order_items', 24000::BIGINT),
            ('retail', 'payments', 10000::BIGINT),
            ('ecommerce', 'users', 5000::BIGINT),
            ('ecommerce', 'products', 500::BIGINT),
            ('ecommerce', 'campaigns', 50::BIGINT),
            ('ecommerce', 'sessions', 8000::BIGINT),
            ('ecommerce', 'events', 30000::BIGINT),
            ('hr', 'departments', 12::BIGINT),
            ('hr', 'employees', 2000::BIGINT),
            ('hr', 'attendance', 20000::BIGINT),
            ('hr', 'performance_reviews', 4000::BIGINT),
            ('hr', 'leave_requests', 2000::BIGINT),
            ('hr', 'salary_history', 3000::BIGINT)
        ) AS t(schema_name, table_name, expected_count)
    LOOP
        EXECUTE format(
            'SELECT COUNT(*) FROM %I.%I',
            r.schema_name,
            r.table_name
        ) INTO actual_count;

        RAISE NOTICE '%.%: % rows',
            r.schema_name,
            r.table_name,
            actual_count;

        IF actual_count <> r.expected_count THEN
            RAISE EXCEPTION
                'Row count mismatch for %.%: expected %, found %',
                r.schema_name,
                r.table_name,
                r.expected_count,
                actual_count;
        END IF;
    END LOOP;
END $$;

-- --------------------------------------------------
-- Synchronize identity sequences
-- --------------------------------------------------

DO $$
DECLARE
    r RECORD;
    max_id BIGINT;
BEGIN
    FOR r IN
        SELECT *
        FROM (VALUES
            ('retail', 'customers', 'customer_id'),
            ('retail', 'products', 'product_id'),
            ('retail', 'orders', 'order_id'),
            ('retail', 'order_items', 'order_item_id'),
            ('retail', 'payments', 'payment_id'),
            ('ecommerce', 'users', 'user_id'),
            ('ecommerce', 'products', 'product_id'),
            ('ecommerce', 'campaigns', 'campaign_id'),
            ('ecommerce', 'sessions', 'session_id'),
            ('ecommerce', 'events', 'event_id'),
            ('hr', 'departments', 'department_id'),
            ('hr', 'employees', 'employee_id'),
            ('hr', 'attendance', 'attendance_id'),
            ('hr', 'performance_reviews', 'review_id'),
            ('hr', 'leave_requests', 'leave_id'),
            ('hr', 'salary_history', 'salary_record_id')
        ) AS t(schema_name, table_name, column_name)
    LOOP
        EXECUTE format(
            'SELECT MAX(%I) FROM %I.%I',
            r.column_name,
            r.schema_name,
            r.table_name
        ) INTO max_id;

        PERFORM setval(
            pg_get_serial_sequence(
                format('%I.%I', r.schema_name, r.table_name),
                r.column_name
            ),
            max_id,
            true
        );
    END LOOP;
END $$;

COMMIT;

\echo 'All 16 tables loaded and verified successfully.'

SQL

# --------------------------------------------------
# Execute the complete transaction
# --------------------------------------------------

echo "Starting transactional database load..."

docker compose exec -T \
    -e PGPASSWORD="$CHAT_ADMIN_PASSWORD" \
    postgres \
    psql -X \
    -v ON_ERROR_STOP=1 \
    -U "$DB_USER" \
    -d "$DATABASE" \
    -f /dev/stdin < "$SQL_FILE"

echo ""
echo "SUCCESS: All 16 tables loaded."
