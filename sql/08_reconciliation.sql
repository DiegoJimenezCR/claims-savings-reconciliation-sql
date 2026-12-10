USE ClaimsSavings;
GO


-- 7. Edit savings with no finance posting (missing)
SELECT
    e.claim_id,
    e.edit_date,
    e.savings_amount
FROM claim_edits AS e
LEFT JOIN finance_ledger AS f
    ON f.claim_id = e.claim_id
   AND f.entry_type = 'Edit Savings'
WHERE f.ledger_id IS NULL
ORDER BY e.claim_id;


-- 8. Edit savings posted with a different amount (wrong amount)
SELECT
    e.claim_id,
    e.savings_amount AS ops_amount,
    f.amount         AS finance_amount,
    e.savings_amount - f.amount AS difference
FROM claim_edits AS e
JOIN finance_ledger AS f
    ON f.claim_id = e.claim_id
   AND f.entry_type = 'Edit Savings'
WHERE f.amount <> e.savings_amount
ORDER BY e.claim_id;

-- 9. Edit savings posted more than 30 days after the edit (late posting)

SELECT
    e.claim_id,
    e.edit_date,
    f.posting_date,
    DATEDIFF(day, e.edit_date,
    f.posting_date) AS days_to_post
FROM claim_edits AS e
JOIN finance_ledger AS f
ON f.claim_id = e.claim_id
AND f.entry_type = 'Edit Savings'
WHERE DATEDIFF(day, e.edit_date,
f.posting_date) > 30
ORDER BY days_to_post DESC;


-- 10. Finance posting for claims that don't exist

SELECT
    f.ledger_id,
    f.claim_id,
    f.entry_type,
    f.amount,
    f.posting_date
FROM finance_ledger AS f
LEFT JOIN claims AS c
ON c.claim_id = f.claim_id
WHERE c.claim_id IS NULL
ORDER BY f.claim_id;

-- 11. Operations vs finance totals by entry type (summary)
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