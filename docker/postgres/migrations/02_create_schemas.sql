
-- Create dataset schemas.

CREATE SCHEMA IF NOT EXISTS retail
    AUTHORIZATION chat_admin;

CREATE SCHEMA IF NOT EXISTS ecommerce
    AUTHORIZATION chat_admin;

CREATE SCHEMA IF NOT EXISTS hr
    AUTHORIZATION chat_admin;

\echo 'Migration 02 completed: all dataset schemas created.'
