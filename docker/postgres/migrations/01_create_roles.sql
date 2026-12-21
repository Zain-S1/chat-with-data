
-- Create application-level database roles.

-- Read credentials from the environment through psql.
\getenv admin_password CHAT_ADMIN_PASSWORD
\getenv readonly_password CHAT_READONLY_PASSWORD

-- Create administrative role.
SELECT format(
    'CREATE ROLE chat_admin LOGIN PASSWORD %L',
    :'admin_password'
)
WHERE NOT EXISTS (
    SELECT 1 FROM pg_roles WHERE rolname = 'chat_admin'
)
\gexec

-- Create read-only role.
SELECT format(
    'CREATE ROLE chat_readonly LOGIN PASSWORD %L',
    :'readonly_password'
)
WHERE NOT EXISTS (
    SELECT 1 FROM pg_roles WHERE rolname = 'chat_readonly'
)
\gexec

-- Ensure neither application role has elevated privileges.
ALTER ROLE chat_admin
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

ALTER ROLE chat_readonly
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

-- Prevent application roles from inheriting unintended privileges.
ALTER ROLE chat_admin NOINHERIT;
ALTER ROLE chat_readonly NOINHERIT;

-- Remove unnecessary database creation privileges.
ALTER ROLE chat_admin CONNECTION LIMIT 10;
ALTER ROLE chat_readonly CONNECTION LIMIT 20;

\echo 'Migration 01 completed: application roles are configured.'
