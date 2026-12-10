USE ClaimsSavings;
GO

-- View 1. Edit savings by month (gross, net and lost to appeals)
CREATE OR ALTER VIEW dbo.vw_savings_by_month
AS
SELECT
    DATEFROMPARTS(YEAR(e.edit_date), MONTH(e.edit_date), 1) AS edit_month,
    COUNT(*) AS edit_count,
    SUM(CASE WHEN e.is_overturned = 1 THEN 1 ELSE 0 END) AS overturned_count,
    SUM(e.savings_amount) AS gross_savings,
    SUM(CASE WHEN e.is_overturned = 0 THEN e.savings_amount ELSE 0 END) AS net_savings,
    SUM(CASE WHEN e.is_overturned = 1 THEN e.savings_amount ELSE 0 END) AS lost_savings
FROM claim_edits AS e
GROUP BY DATEFROMPARTS(YEAR(e.edit_date), MONTH(e.edit_date), 1);
GO



-- View 2. Edit savings by rule and month (feeds the rule chart)
CREATE OR ALTER VIEW dbo.vw_savings_by_rule_month
AS
SELECT
    r.rule_code,
    r.rule_category,
    r.is_active,
    DATEFROMPARTS(YEAR(e.edit_date), MONTH(e.edit_date), 1) AS edit_month,
    COUNT(*) AS edit_count,
    SUM(CASE WHEN e.is_overturned = 1 THEN 1 ELSE 0 END) AS overturned_count,
    SUM(e.savings_amount) AS gross_savings,
    SUM(CASE WHEN e.is_overturned = 0 THEN e.savings_amount ELSE 0 END) AS net_savings
FROM claim_edits AS e
JOIN edit_rules AS r
    ON r.rule_id = e.rule_id
GROUP BY
    r.rule_code,
    r.rule_category,
    r.is_active,
    DATEFROMPARTS(YEAR(e.edit_date), MONTH(e.edit_date), 1);
GO


-- View 3. Data as-of date: the latest date found in any table
CREATE OR ALTER VIEW dbo.vw_data_as_of
AS
SELECT MAX(d.latest_date) AS as_of_date
FROM (
    SELECT MAX(edit_date)       FROM claim_edits
    UNION ALL
    SELECT MAX(paid_date)       FROM claims
    UNION ALL
    SELECT MAX(identified_date) FROM overpayments
    UNION ALL
    SELECT MAX(recovered_date)  FROM overpayments
    UNION ALL
    SELECT MAX(posting_date)    FROM finance_ledger
) AS d(latest_date);
GO


-- View 4. Overpayment cases: amounts split by outcome, and age of open cases
CREATE OR ALTER VIEW dbo.vw_recovery_cases
AS
SELECT
    o.overpayment_id,
    o.claim_id,
    o.identified_date,
    DATEFROMPARTS(YEAR(o.identified_date), MONTH(o.identified_date), 1) AS identified_month,
    o.recovery_status,
    o.overpaid_amount,
    o.recovered_amount,
    CASE WHEN o.recovery_status = 'Written Off'
         THEN o.overpaid_amount - o.recovered_amount ELSE 0 END AS written_off_amount,
    CASE WHEN o.recovery_status IN ('Open', 'Partial')
         THEN o.overpaid_amount - o.recovered_amount ELSE 0 END AS open_amount,
    CASE WHEN o.recovery_status IN ('Open', 'Partial')
         THEN DATEDIFF(day, o.identified_date, a.as_of_date) END AS days_open,
    CASE
        WHEN o.recovery_status NOT IN ('Open', 'Partial') THEN 'Closed'
        WHEN DATEDIFF(day, o.identified_date, a.as_of_date) <= 90  THEN '0-90 days'
        WHEN DATEDIFF(day, o.identified_date, a.as_of_date) <= 180 THEN '91-180 days'
        WHEN DATEDIFF(day, o.identified_date, a.as_of_date) <= 365 THEN '181-365 days'
        ELSE 'Over 1 year'
    END AS age_bucket
FROM overpayments AS o
CROSS JOIN dbo.vw_data_as_of AS a;
GO


-- View 5. Reconciliation issues: one row per problem found (Q7-Q10 together)
CREATE OR ALTER VIEW dbo.vw_reconciliation_issues
AS
-- Q7: edit savings never posted in finance
SELECT
    'Missing in finance' AS issue_type,
    'Post'               AS fix_action,
    e.claim_id,
    DATEFROMPARTS(YEAR(e.edit_date), MONTH(e.edit_date), 1) AS issue_month,
    e.savings_amount     AS ops_amount,
    0                    AS finance_amount,
    e.savings_amount     AS gap_effect
FROM claim_edits AS e
LEFT JOIN finance_ledger AS f
    ON f.claim_id = e.claim_id
    AND f.entry_type = 'Edit Savings'
WHERE f.ledger_id IS NULL

UNION ALL

-- Q8: posted with a different amount
SELECT
    'Wrong amount', 'Correct',
    e.claim_id,
    DATEFROMPARTS(YEAR(e.edit_date), MONTH(e.edit_date), 1),
    e.savings_amount,
    f.amount,
    e.savings_amount - f.amount
FROM claim_edits AS e
JOIN finance_ledger AS f
    ON f.claim_id = e.claim_id
    AND f.entry_type = 'Edit Savings'
WHERE f.amount <> e.savings_amount

UNION ALL

-- Q9: posted more than 30 days after the edit (timing only)
SELECT
    'Late posting', 'Speed up',
    e.claim_id,
    DATEFROMPARTS(YEAR(e.edit_date), MONTH(e.edit_date), 1),
    e.savings_amount,
    f.amount,
    0
FROM claim_edits AS e
JOIN finance_ledger AS f
    ON f.claim_id = e.claim_id
    AND f.entry_type = 'Edit Savings'
WHERE DATEDIFF(day, e.edit_date, f.posting_date) > 30

UNION ALL

-- Q10: finance postings for claims that don't exist
SELECT
    'Unknown claim', 'Investigate',
    f.claim_id,
    DATEFROMPARTS(YEAR(f.posting_date), MONTH(f.posting_date), 1),
    0,
    f.amount,
    -f.amount
FROM finance_ledger AS f
LEFT JOIN claims AS c
    ON c.claim_id = f.claim_id
WHERE c.claim_id IS NULL;
GO


-- View 6. Operations vs finance totals by entry type (Q11 as a view)
CREATE OR ALTER VIEW dbo.vw_ops_vs_finance
AS
WITH totals AS (
    SELECT 'Edit Savings' AS entry_type,
           (SELECT SUM(savings_amount) FROM claim_edits) AS ops_amount,
           (SELECT SUM(amount) FROM finance_ledger WHERE entry_type = 'Edit Savings') AS finance_amount
    UNION ALL
    SELECT 'Reversal',
           (SELECT -SUM(savings_amount) FROM claim_edits WHERE is_overturned = 1),
           (SELECT SUM(amount) FROM finance_ledger WHERE entry_type = 'Reversal')
    UNION ALL
    SELECT 'Recovery',
           (SELECT SUM(recovered_amount) FROM overpayments),
           (SELECT SUM(amount) FROM finance_ledger WHERE entry_type = 'Recovery')
)
SELECT
    entry_type,
    ops_amount,
    finance_amount,
    ops_amount - finance_amount AS difference
FROM totals;
GO