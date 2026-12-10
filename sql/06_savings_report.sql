USE ClaimsSavings;
GO

--- 1. Edit savings by rule (gross, and net of overturned edits)---

SELECT

	r.rule_code,
	r.rule_category,
	COUNT(*) AS edit_count,
	SUM(e.savings_amount) AS gross_savings,
	SUM(CASE WHEN e.is_overturned = 0 THEN
e.savings_amount ELSE 0 END) AS net_savings
FROM claim_edits AS e
JOIN edit_rules AS r
	ON r.rule_id = e.rule_id
GROUP BY r.rule_code, r.rule_category
ORDER BY net_savings DESC;



-- 2. Edit savings by motnh (gross, and net of overturned edits

 SELECT
	FORMAT(e.edit_date,'yyyy-MM') AS edit_month,
	COUNT(*) AS edit_count,
	SUM(e.savings_amount)	 AS gross_savings,
	SUM(CASE WHEN e.is_overturned = 0 THEN
e.savings_amount ELSE 0 END) AS net_savings
FROM claim_edits AS e
GROUP BY FORMAT(e.edit_date,'yyyy-MM')
ORDER BY edit_month;


-- 3. Savings lost to appeals (overturned edits)
SELECT
    COUNT(*) AS total_edits,
    SUM(CASE WHEN e.is_overturned = 1 THEN 1 ELSE 0 END) AS overturned_edits,
    SUM(e.savings_amount) AS gross_savings,
    SUM(CASE WHEN e.is_overturned = 1 THEN e.savings_amount ELSE 0 END) AS lost_savings
FROM claim_edits AS e;
