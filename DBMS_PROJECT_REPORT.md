# HealFindeed — Combined DBMS & Full Stack Web Application Report

## 1. Problem Statement & Objectives
**HealFindeed** is a full-stack healthcare investment management web application built with **Django** and **MySQL**. It solves fragmented healthcare capital allocation and compliance verification by unifying three distinct user roles (**Admin**, **Intermediary/Agent**, and **Customer**) over a normalized relational database (`healfindeed_db`) using `managed = False` Django ORM models.

## 2. Relational Schema & Constraints (7 Application Tables)
1. `roles(role_id PK, role_name UNIQUE NOT NULL, description NOT NULL, access_level DEFAULT 1 CHECK(1..10))`
2. `user_accounts(user_id PK, role_id FK, full_name NOT NULL, email UNIQUE NOT NULL, password_hash NOT NULL, age CHECK(age >= 18), education NOT NULL, phone NOT NULL, city DEFAULT 'Bengaluru', specialization_or_goal, is_active DEFAULT 1, created_at)`
3. `healthcare_services(service_id PK, service_code UNIQUE NOT NULL, service_name NOT NULL, category NOT NULL, risk_level DEFAULT 'Moderate', min_investment CHECK(>= 500), expected_annual_return NOT NULL, summary NOT NULL, is_available DEFAULT 1)`
4. `investment_portfolios(portfolio_id PK, portfolio_title NOT NULL, customer_id FK, agent_id FK, invested_amount CHECK(> 0), status DEFAULT 'Active', notes, created_at)`
5. `portfolio_service_allocations(allocation_id PK, portfolio_id FK, service_id FK, allocation_percent CHECK(0..100), allocated_on, UNIQUE(portfolio_id, service_id))` — **Many-to-Many Junction Table**
6. `compliance_documents(document_id PK, uploader_id FK, uploader_role_name NOT NULL, portfolio_id FK, document_title NOT NULL, document_type, file_path NOT NULL, visibility_scope, verification_status, uploaded_at)`
7. `audit_logs(log_id PK, actor_id FK, action_type, target_table, details, logged_at)`

## 3. Entity-Relationship (ER) Summary
- `roles` (1) ——< (N) `user_accounts`
- `user_accounts` [Customer] (1) ——< (N) `investment_portfolios`
- `user_accounts` [Agent] (1) ——< (N) `investment_portfolios`
- `investment_portfolios` (M) >——< (N) `healthcare_services` via `portfolio_service_allocations`
- `user_accounts` (1) ——< (N) `compliance_documents`
- `user_accounts` (1) ——< (N) `audit_logs`

## 4. Normalization Justification (1NF, 2NF, 3NF)
- **First Normal Form (1NF):** Every column holds atomic values (no comma-separated service lists inside `investment_portfolios`), and every table has an explicit `AUTO_INCREMENT` primary key.
- **Second Normal Form (2NF):** In the junction table `portfolio_service_allocations`, `allocation_percent` and `allocated_on` depend on the entire composite key `(portfolio_id, service_id)`, eliminating partial dependencies.
- **Third Normal Form (3NF):** Role descriptions and access levels are separated into `roles` rather than repeated inside `user_accounts` (eliminating transitive dependency `user_id -> role_id -> access_level`), and service metadata resides strictly in `healthcare_services`.
