
BEGIN;

CREATE TABLE ecommerce.users (
    user_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    registration_date DATE NOT NULL,
    country VARCHAR(100) NOT NULL,
    device_preference VARCHAR(30),
    acquisition_channel VARCHAR(50) NOT NULL
);

CREATE TABLE ecommerce.products (
    product_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    category VARCHAR(100) NOT NULL,
    price NUMERIC(12,2) NOT NULL CHECK (price >= 0),
    brand VARCHAR(100)
);

CREATE TABLE ecommerce.campaigns (
    campaign_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    campaign_name VARCHAR(200) NOT NULL,
    campaign_type VARCHAR(50) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    marketing_budget NUMERIC(14,2) NOT NULL
        CHECK (marketing_budget >= 0),
    CONSTRAINT chk_campaign_dates CHECK (end_date >= start_date)
);

CREATE TABLE ecommerce.sessions (
    session_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL,
    campaign_id BIGINT,
    session_start TIMESTAMP NOT NULL,
    session_end TIMESTAMP NOT NULL,
    device_type VARCHAR(30) NOT NULL,
    traffic_source VARCHAR(50) NOT NULL,

    CONSTRAINT fk_sessions_user
        FOREIGN KEY (user_id)
        REFERENCES ecommerce.users(user_id),

    CONSTRAINT fk_sessions_campaign
        FOREIGN KEY (campaign_id)
        REFERENCES ecommerce.campaigns(campaign_id),

    CONSTRAINT chk_session_dates
        CHECK (session_end >= session_start)
);

CREATE TABLE ecommerce.events (
    event_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    event_type VARCHAR(30) NOT NULL,
    event_timestamp TIMESTAMP NOT NULL,
    event_value NUMERIC(12,2),

    CONSTRAINT fk_events_session
        FOREIGN KEY (session_id)
        REFERENCES ecommerce.sessions(session_id),

    CONSTRAINT fk_events_product
        FOREIGN KEY (product_id)
        REFERENCES ecommerce.products(product_id),

    CONSTRAINT chk_event_type
        CHECK (event_type IN (
            'page_view',
            'product_view',
            'add_to_cart',
            'checkout',
            'purchase'
        )),

    CONSTRAINT chk_event_value
        CHECK (event_value IS NULL OR event_value >= 0)
);

CREATE INDEX idx_sessions_user_id
    ON ecommerce.sessions(user_id);

CREATE INDEX idx_sessions_campaign_id
    ON ecommerce.sessions(campaign_id);

CREATE INDEX idx_sessions_start
    ON ecommerce.sessions(session_start);

CREATE INDEX idx_events_session_id
    ON ecommerce.events(session_id);

CREATE INDEX idx_events_product_id
    ON ecommerce.events(product_id);

CREATE INDEX idx_events_timestamp
    ON ecommerce.events(event_timestamp);

CREATE INDEX idx_events_type
    ON ecommerce.events(event_type);

COMMIT;
