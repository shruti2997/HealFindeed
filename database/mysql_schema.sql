-- ============================================================================
-- HealFindeed Healthcare Investment Platform - MySQL DDL & Seed Data
-- Run this script in MySQL Workbench BEFORE launching the Django application.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS healfindeed_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE healfindeed_db;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS audit_logs;
DROP TABLE IF EXISTS compliance_documents;
DROP TABLE IF EXISTS portfolio_service_allocations;
DROP TABLE IF EXISTS investment_portfolios;
DROP TABLE IF EXISTS healthcare_services;
DROP TABLE IF EXISTS user_accounts;
DROP TABLE IF EXISTS roles;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE roles (
    role_id INT AUTO_INCREMENT PRIMARY KEY,
    role_name VARCHAR(30) NOT NULL UNIQUE,
    description VARCHAR(255) NOT NULL,
    access_level INT NOT NULL DEFAULT 1,
    CONSTRAINT chk_role_access_level CHECK (access_level BETWEEN 1 AND 10)
) ENGINE=InnoDB;

CREATE TABLE user_accounts (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    role_id INT NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    age INT NOT NULL,
    education VARCHAR(120) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    city VARCHAR(80) NOT NULL DEFAULT 'Bengaluru',
    specialization_or_goal VARCHAR(150) NOT NULL DEFAULT 'Healthcare Growth Fund',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_user_role FOREIGN KEY (role_id) REFERENCES roles(role_id) ON DELETE RESTRICT,
    CONSTRAINT chk_user_age CHECK (age >= 18)
) ENGINE=InnoDB;

CREATE TABLE healthcare_services (
    service_id INT AUTO_INCREMENT PRIMARY KEY,
    service_code VARCHAR(20) NOT NULL UNIQUE,
    service_name VARCHAR(120) NOT NULL,
    category VARCHAR(60) NOT NULL,
    risk_level VARCHAR(20) NOT NULL DEFAULT 'Moderate',
    min_investment DECIMAL(12, 2) NOT NULL,
    expected_annual_return DECIMAL(5, 2) NOT NULL,
    summary TEXT NOT NULL,
    is_available TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT chk_min_investment CHECK (min_investment >= 500.00)
) ENGINE=InnoDB;

CREATE TABLE investment_portfolios (
    portfolio_id INT AUTO_INCREMENT PRIMARY KEY,
    portfolio_title VARCHAR(120) NOT NULL,
    customer_id INT NOT NULL,
    agent_id INT NULL,
    invested_amount DECIMAL(12, 2) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'Active',
    notes VARCHAR(255) NOT NULL DEFAULT '',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_portfolio_customer FOREIGN KEY (customer_id) REFERENCES user_accounts(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_portfolio_agent FOREIGN KEY (agent_id) REFERENCES user_accounts(user_id) ON DELETE SET NULL,
    CONSTRAINT chk_invested_amount CHECK (invested_amount > 0)
) ENGINE=InnoDB;

CREATE TABLE portfolio_service_allocations (
    allocation_id INT AUTO_INCREMENT PRIMARY KEY,
    portfolio_id INT NOT NULL,
    service_id INT NOT NULL,
    allocation_percent DECIMAL(5, 2) NOT NULL DEFAULT 100.00,
    allocated_on DATE NOT NULL DEFAULT (CURRENT_DATE),
    CONSTRAINT fk_alloc_portfolio FOREIGN KEY (portfolio_id) REFERENCES investment_portfolios(portfolio_id) ON DELETE CASCADE,
    CONSTRAINT fk_alloc_service FOREIGN KEY (service_id) REFERENCES healthcare_services(service_id) ON DELETE CASCADE,
    CONSTRAINT uq_portfolio_service UNIQUE (portfolio_id, service_id),
    CONSTRAINT chk_alloc_percent CHECK (allocation_percent > 0 AND allocation_percent <= 100.00)
) ENGINE=InnoDB;

CREATE TABLE compliance_documents (
    document_id INT AUTO_INCREMENT PRIMARY KEY,
    uploader_id INT NOT NULL,
    uploader_role_name VARCHAR(30) NOT NULL,
    portfolio_id INT NULL,
    document_title VARCHAR(150) NOT NULL,
    document_type VARCHAR(50) NOT NULL DEFAULT 'KYC / Investment Brief',
    file_path VARCHAR(255) NOT NULL,
    visibility_scope VARCHAR(40) NOT NULL DEFAULT 'ADMIN_AND_AGENT',
    verification_status VARCHAR(30) NOT NULL DEFAULT 'Pending Review',
    uploaded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_doc_uploader FOREIGN KEY (uploader_id) REFERENCES user_accounts(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_doc_portfolio FOREIGN KEY (portfolio_id) REFERENCES investment_portfolios(portfolio_id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE audit_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    actor_id INT NULL,
    action_type VARCHAR(40) NOT NULL,
    target_table VARCHAR(60) NOT NULL,
    details VARCHAR(255) NOT NULL,
    logged_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_actor FOREIGN KEY (actor_id) REFERENCES user_accounts(user_id) ON DELETE SET NULL
) ENGINE=InnoDB;

INSERT INTO roles (role_name, description, access_level) VALUES
('ADMIN', 'Overall Platform Controller with full governance', 10),
('AGENT', 'Intermediary Investment Facilitator with Admin & Customer document access', 5),
('CUSTOMER', 'Healthcare Investor managing personal portfolios and KYC uploads', 1);

INSERT INTO user_accounts (role_id, full_name, email, password_hash, age, education, phone, city, specialization_or_goal) VALUES
(1, 'Dr. Vikram Menon', 'admin@healfindeed.com', 'placeholder_run_reset_demo_passwords', 42, 'MD, MBA Healthcare Management', '+91 9845011101', 'Bengaluru', 'Platform Governance & Risk'),
(2, 'Rohan Kulkarni', 'agent@healfindeed.com', 'placeholder_run_reset_demo_passwords', 33, 'CFA, M.Com Finance', '+91 9845022202', 'Bengaluru', 'Hospital REIT & MedTech Advisory'),
(3, 'Meera Nair', 'customer@healfindeed.com', 'placeholder_run_reset_demo_passwords', 29, 'MSc Biotechnology', '+91 9845033303', 'Bengaluru', 'Long-Term Diagnostic & Oncology Equity'),
(3, 'Arjun Deshmukh', 'arjun@healfindeed.com', 'placeholder_run_reset_demo_passwords', 36, 'B.Tech Biomedical Engineering', '+91 9845044404', 'Mumbai', 'Surgical Robotics Venture Fund');

INSERT INTO healthcare_services (service_code, service_name, category, risk_level, min_investment, expected_annual_return, summary) VALUES
('HF-HOSP-01', 'Multi-Specialty Hospital Infrastructure REIT', 'Hospital REIT', 'Low', 25000.00, 11.50, 'Yield-generating equity backed by Tier-1 NABH-accredited hospital real estate leases.'),
('HF-DIAG-02', 'Precision Diagnostics & Genomics Fund', 'Biotech & Genomics', 'Moderate', 15000.00, 15.80, 'Growth capital allocated to molecular pathology labs and automated diagnostic chains.'),
('HF-MEDT-03', 'Surgical Robotics & AI MedTech Venture', 'MedTech Innovation', 'High', 50000.00, 21.40, 'Early-growth equity in minimally invasive surgical devices and clinical AI imaging.'),
('HF-PHAR-04', 'Cold-Chain Biologics & Vaccine Logistics Bond', 'Healthcare Supply Chain', 'Low', 10000.00, 9.75, 'Fixed-income healthcare infrastructure bond supporting temperature-controlled biologics.');

INSERT INTO investment_portfolios (portfolio_title, customer_id, agent_id, invested_amount, status, notes) VALUES
('Bengaluru Clinical Infrastructure Basket', 3, 2, 120000.00, 'Active', 'Balanced hospital REIT and diagnostics allocation'),
('MedTech Growth Horizon 2026', 4, 2, 200000.00, 'Active', 'High-growth surgical robotics mandate');

INSERT INTO portfolio_service_allocations (portfolio_id, service_id, allocation_percent) VALUES
(1, 1, 60.00),
(1, 2, 40.00),
(2, 2, 30.00),
(2, 3, 70.00);
