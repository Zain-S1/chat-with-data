
-- Configure schema ownership and application permissions.

-- Database access.
GRANT CONNECT ON DATABASE chat_with_data
    TO chat_admin, chat_readonly;

-- Administrative permissions.
GRANT USAGE, CREATE ON SCHEMA retail, ecommerce, hr
    TO chat_admin;

-- Read-only schema access.
GRANT USAGE ON SCHEMA retail, ecommerce, hr
    TO chat_readonly;

-- Prevent public schema modifications.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM chat_admin, chat_readonly;

-- Grant SELECT on existing tables.
GRANT SELECT ON ALL TABLES IN SCHEMA retail
    TO chat_readonly;

GRANT SELECT ON ALL TABLES IN SCHEMA ecommerce
    TO chat_readonly;

GRANT SELECT ON ALL TABLES IN SCHEMA hr
    TO chat_readonly;

-- Grant default SELECT privileges on future tables
-- created by chat_admin.
ALTER DEFAULT PRIVILEGES FOR ROLE chat_admin
    IN SCHEMA retail
    GRANT SELECT ON TABLES TO chat_readonly;

ALTER DEFAULT PRIVILEGES FOR ROLE chat_admin
    IN SCHEMA ecommerce
    GRANT SELECT ON TABLES TO chat_readonly;

ALTER DEFAULT PRIVILEGES FOR ROLE chat_admin
    IN SCHEMA hr
    GRANT SELECT ON TABLES TO chat_readonly;

-- Explicitly remove write permissions from the application role.
REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
    ON ALL TABLES IN SCHEMA retail, ecommerce, hr
    FROM chat_readonly;

\echo 'Migration 03 completed: database privileges configured.'
