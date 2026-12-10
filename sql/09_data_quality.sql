USE ClaimsSavings;
GO

-- 12. Claim edits that used an inactive rule

SELECT
	e.claim_edit_id,
	e.claim_id,
	r.rule_code,
	r.rule_name,
	e.edit_date,
	e.savings_amount,
	e.is_overturned
FROM claim_edits AS e
JOIN edit_rules AS r
	ON r.rule_id = e.rule_id
WHERE r.is_active = 0
ORDER BY e.edit_date;
