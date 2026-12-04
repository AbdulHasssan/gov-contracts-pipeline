-- Total number of contracts and total amount spent in each fiscal year
SELECT fiscal_year,
       COUNT(*)                         AS num_contracts,
       ROUND(SUM(total_value) / 1e9, 1) AS spend_billions
FROM contracts
GROUP BY fiscal_year
ORDER BY fiscal_year;