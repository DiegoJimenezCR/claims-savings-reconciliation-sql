USE ClaimsSavings;
GO

-- Empty all tables first, so this file can run again safely
DELETE FROM finance_ledger;
DELETE FROM overpayments;
DELETE FROM claim_edits;
DELETE FROM claims;
DELETE FROM edit_rules;
DELETE FROM members;
DELETE FROM providers;
GO

BULK INSERT providers
FROM 'C:\Users\diego\Projects\claims-savings-reconciliation-sql\data\providers.csv'
WITH (
    FORMAT = 'CSV',
    FIRSTROW = 2
);
GO

BULK INSERT members
FROM 'C:\Users\diego\Projects\claims-savings-reconciliation-sql\data\members.csv'
WITH (
    FORMAT = 'CSV',
    FIRSTROW = 2
);
GO

BULK INSERT edit_rules
FROM 'C:\Users\diego\Projects\claims-savings-reconciliation-sql\data\edit_rules.csv'
WITH (
    FORMAT = 'CSV',
    FIRSTROW = 2
);
GO

BULK INSERT claims
FROM 'C:\Users\diego\Projects\claims-savings-reconciliation-sql\data\claims.csv'
WITH (
    FORMAT = 'CSV',
    FIRSTROW = 2
);
GO

BULK INSERT claim_edits
FROM 'C:\Users\diego\Projects\claims-savings-reconciliation-sql\data\claim_edits.csv'
WITH (
    FORMAT = 'CSV',
    FIRSTROW = 2
);
GO

BULK INSERT overpayments
FROM 'C:\Users\diego\Projects\claims-savings-reconciliation-sql\data\overpayments.csv'
WITH (
    FORMAT = 'CSV',
    FIRSTROW = 2
);
GO


BULK INSERT finance_ledger
FROM 'C:\Users\diego\Projects\claims-savings-reconciliation-sql\data\finance_ledger.csv'
WITH (
    FORMAT = 'CSV',
    FIRSTROW = 2
);
GO

SELECT 'providers' AS table_name, COUNT(*) AS row_count FROM providers
UNION ALL
SELECT 'members', COUNT(*) FROM members
UNION ALL
SELECT 'edit_rules', COUNT(*) FROM edit_rules
UNION ALL
SELECT 'claims', COUNT(*) FROM claims
UNION ALL
SELECT 'claim_edits', COUNT(*) FROM claim_edits
UNION ALL
SELECT 'overpayments', COUNT(*) FROM overpayments
UNION ALL
SELECT 'finance_ledger', COUNT(*) FROM finance_ledger;
