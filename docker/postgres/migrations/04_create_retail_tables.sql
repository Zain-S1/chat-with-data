-- Purpose: Create the Retail Analytics relational data model.

-- 1. Customers
CREATE TABLE retail.customers (
    customer_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    gender VARCHAR(30),
    city VARCHAR(100),
    country VARCHAR(100) NOT NULL,
    registration_date DATE NOT NULL,
    date_of_birth DATE,

    CONSTRAINT chk_customers_gender
        CHECK (
            gender IS NULL OR gender IN (
                'male', 'female', 'other', 'prefer_not_to_say'
            )
        )
);

-- 2. Products
CREATE TABLE retail.products (
    product_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    category VARCHAR(100) NOT NULL,
    brand VARCHAR(100),
    unit_price NUMERIC(12, 2) NOT NULL,
    cost_price NUMERIC(12, 2) NOT NULL,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT chk_products_unit_price
        CHECK (unit_price >= 0),

    CONSTRAINT chk_products_cost_price
        CHECK (cost_price >= 0),

    CONSTRAINT chk_products_stock
        CHECK (stock_quantity >= 0)
);

-- 3. Orders
CREATE TABLE retail.orders (
    order_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    order_date TIMESTAMP NOT NULL,
    order_status VARCHAR(30) NOT NULL,
    total_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    shipping_city VARCHAR(100),
    shipping_country VARCHAR(100) NOT NULL,

    CONSTRAINT fk_orders_customer
        FOREIGN KEY (customer_id)
        REFERENCES retail.customers(customer_id),

    CONSTRAINT chk_orders_status
        CHECK (
            order_status IN (
                'pending', 'processing', 'shipped',
                'delivered', 'cancelled', 'returned'
            )
        ),

    CONSTRAINT chk_orders_total
        CHECK (total_amount >= 0)
);

-- 4. Order Items
CREATE TABLE retail.order_items (
    order_item_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL,
    discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,

    line_total NUMERIC(12, 2)
        GENERATED ALWAYS AS (
            quantity * unit_price - discount_amount
        ) STORED,

    CONSTRAINT fk_order_items_order
        FOREIGN KEY (order_id)
        REFERENCES retail.orders(order_id),

    CONSTRAINT fk_order_items_product
        FOREIGN KEY (product_id)
        REFERENCES retail.products(product_id),

    CONSTRAINT chk_order_items_quantity
        CHECK (quantity > 0),

    CONSTRAINT chk_order_items_unit_price
        CHECK (unit_price >= 0),

    CONSTRAINT chk_order_items_discount
        CHECK (
            discount_amount >= 0
            AND discount_amount <= quantity * unit_price
        ),

    CONSTRAINT uq_order_items_order_product
        UNIQUE (order_id, product_id)
);

-- 5. Payments
CREATE TABLE retail.payments (
    payment_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id BIGINT NOT NULL,
    payment_date TIMESTAMP NOT NULL,
    payment_method VARCHAR(30) NOT NULL,
    payment_status VARCHAR(30) NOT NULL,
    amount NUMERIC(12, 2) NOT NULL,

    CONSTRAINT fk_payments_order
        FOREIGN KEY (order_id)
        REFERENCES retail.orders(order_id),

    CONSTRAINT chk_payments_method
        CHECK (
            payment_method IN (
                'card', 'cash', 'bank_transfer', 'digital_wallet'
            )
        ),

    CONSTRAINT chk_payments_status
        CHECK (
            payment_status IN (
                'pending', 'completed', 'failed', 'refunded'
            )
        ),

    CONSTRAINT chk_payments_amount
        CHECK (amount >= 0)
);

-- Indexes for common joins and analytical queries.
CREATE INDEX idx_orders_customer_id
    ON retail.orders(customer_id);

CREATE INDEX idx_orders_order_date
    ON retail.orders(order_date);

CREATE INDEX idx_orders_status
    ON retail.orders(order_status);

CREATE INDEX idx_order_items_product_id
    ON retail.order_items(product_id);

CREATE INDEX idx_payments_order_id
    ON retail.payments(order_id);

CREATE INDEX idx_payments_payment_date
    ON retail.payments(payment_date);

CREATE INDEX idx_products_category
    ON retail.products(category);

\echo 'Migration 04 completed: Retail tables and indexes created.'
