USE ClaimsSavings;
GO

 -- 4. Recovery rate: how much we overpaid and how much came back

 SELECT

	COUNT(*) AS overpayment_cases,
	SUM(o.overpaid_amount) AS total_overpaid,
	SUM(o.recovered_amount) AS total_recovered,
	CAST(100.0 * SUM(o.recovered_amount) / SUM(o.overpaid_amount)
	AS DECIMAL(5,1)) AS recovery_rate_pct
	FROM overpayments AS o;

SELECT

	o.recovery_status AS recovery_status,
	COUNT(*) AS cases,
	SUM(o.overpaid_amount) AS total_overpaid,
	SUM(o.recovered_amount) AS total_recovered
FROM overpayments AS o
GROUP BY o.recovery_status
ORDER BY cases DESC;


-- 5. Overpayment cases by recovery status

SELECT TOP (10)
	o.overpayment_id,
	o.claim_id,
	o.identified_date,
	o.overpaid_amount,
	DATEDIFF(day, o.identified_date, GETDATE()) AS days_open
	FROM overpayments AS o
	WHERE o.recovery_status = 'Open'
	ORDER BY o.identified_date ASC;