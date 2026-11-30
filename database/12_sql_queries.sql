-- ============================================================================
-- HealFindeed - 12 Required DBMS SQL Queries (Run in MySQL Workbench)
-- ============================================================================
USE healfindeed_db;

-- 1. SELECT: Retrieve all records from healthcare_services
SELECT * FROM healthcare_services;

-- 2. WHERE: Filter customers aged 25 or older residing in Bengaluru
SELECT user_id, full_name, age, education, city
FROM user_accounts
WHERE role_id = 3 AND age >= 25 AND city = 'Bengaluru';

-- 3. ORDER BY / DISTINCT: Retrieve unique healthcare categories & sort services by yield
SELECT DISTINCT category FROM healthcare_services;
SELECT service_code, service_name, expected_annual_return
FROM healthcare_services
ORDER BY expected_annual_return DESC;

-- 4. AGGREGATE FUNCTIONS: Count portfolios, total, average, min, and max investment
SELECT
    COUNT(portfolio_id) AS total_portfolios,
    SUM(invested_amount) AS total_capital_inr,
    AVG(invested_amount) AS avg_portfolio_size,
    MIN(invested_amount) AS smallest_portfolio,
    MAX(invested_amount) AS largest_portfolio
FROM investment_portfolios;

-- 5. GROUP BY: Summarize total invested capital and portfolio count by status
SELECT status, COUNT(portfolio_id) AS portfolio_count, SUM(invested_amount) AS total_amount
FROM investment_portfolios
GROUP BY status;

-- 6. HAVING: Filter grouped customer portfolios whose total investment exceeds 100,000
SELECT customer_id, COUNT(portfolio_id) AS num_portfolios, SUM(invested_amount) AS total_invested
FROM investment_portfolios
GROUP BY customer_id
HAVING SUM(invested_amount) > 100000.00;

-- 7. INNER JOIN: Combine user_accounts with their assigned roles
SELECT u.user_id, u.full_name, u.email, u.age, u.education, r.role_name
FROM user_accounts u
INNER JOIN roles r ON u.role_id = r.role_id;

-- 8. JOIN 3 TABLES: Portfolio details with Customer name and allocated Healthcare Services
SELECT
    p.portfolio_title,
    u.full_name AS customer_name,
    s.service_code,
    s.service_name,
    psa.allocation_percent
FROM investment_portfolios p
INNER JOIN user_accounts u ON p.customer_id = u.user_id
INNER JOIN portfolio_service_allocations psa ON p.portfolio_id = psa.portfolio_id
INNER JOIN healthcare_services s ON psa.service_id = s.service_id;

-- 9. LEFT JOIN: Identify healthcare services not yet allocated to any portfolio
SELECT s.service_code, s.service_name, psa.portfolio_id
FROM healthcare_services s
LEFT JOIN portfolio_service_allocations psa ON s.service_id = psa.service_id
WHERE psa.portfolio_id IS NULL;

-- 10. SUBQUERY: Find portfolios with invested_amount above the overall average
SELECT portfolio_id, portfolio_title, invested_amount
FROM investment_portfolios
WHERE invested_amount > (
    SELECT AVG(invested_amount) FROM investment_portfolios
);

-- 11. INSERT: Insert a new healthcare service and verify
INSERT INTO healthcare_services (service_code, service_name, category, risk_level, min_investment, expected_annual_return, summary)
VALUES ('HF-TELE-05', 'Rural Telemedicine & Digital Health Fund', 'Digital Health', 'Moderate', 12000.00, 14.20, 'Expansion capital for tele-ICU and remote primary care networks.');
SELECT * FROM healthcare_services WHERE service_code = 'HF-TELE-05';

-- 12. UPDATE / DELETE: Modify and delete the test service record and verify
UPDATE healthcare_services
SET expected_annual_return = 15.00
WHERE service_code = 'HF-TELE-05';
SELECT service_code, expected_annual_return FROM healthcare_services WHERE service_code = 'HF-TELE-05';

DELETE FROM healthcare_services WHERE service_code = 'HF-TELE-05';
SELECT * FROM healthcare_services WHERE service_code = 'HF-TELE-05';
