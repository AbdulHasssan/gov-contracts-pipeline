-- Total number of contracts and total amount spent in each fiscal year
    -- 2018-19 and 2025-26 are partial years
SELECT fiscal_year,
       COUNT(*)                         AS num_contracts,
       ROUND(SUM(total_value) / 1e9, 1) AS spend_billions
FROM contracts
GROUP BY fiscal_year
ORDER BY fiscal_year;

-- Cause of the spike in 2024-25 contract spending
SELECT vendor_clean,
       department,
       contract_date,
       ROUND(total_value / 1e9, 2) AS value_billions
FROM contracts
WHERE fiscal_year = '2024-25'
ORDER BY total_value DESC
LIMIT 10;

--  Share of contracts and of spend that were sole-sourced, by department
-- Full fiscal years only (2019-20 to 2024-25); departments with 1,000+ contracts
SELECT department,
       COUNT(*) AS num_contracts,
       ROUND(100.0 * SUM(CASE WHEN is_sole_source THEN 1 ELSE 0 END) / COUNT(*), 1)
           AS pct_contracts_sole_source,
       ROUND(100.0 * SUM(CASE WHEN is_sole_source THEN total_value ELSE 0 END) / SUM(total_value), 1)
           AS pct_spend_sole_source
FROM contracts
WHERE fiscal_year NOT IN ('2018-19', '2025-26')
GROUP BY department
HAVING COUNT(*) >= 1000
ORDER BY pct_contracts_sole_source DESC;

-- Q2b: Largest sole-sourced contracts at the Public Health Agency
SELECT vendor_clean,
       contract_date,
       ROUND(total_value / 1e6, 1) AS value_millions,
       description
FROM contracts
WHERE department = 'Public Health Agency of Canada'
  AND is_sole_source
ORDER BY total_value DESC
LIMIT 10;