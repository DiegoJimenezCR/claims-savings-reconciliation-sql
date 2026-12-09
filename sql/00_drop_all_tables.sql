-- Run this first to rebuild all tables from zero --
USE ClaimsSavings;
GO

DROP TABLE IF EXISTS finance_ledger;
DROP TABLE IF EXISTS overpayments;
DROP TABLE IF EXISTS claim_edits;
DROP TABLE IF EXISTS claims;
DROP TABLE IF EXISTS edit_rules;
DROP TABLE IF EXISTS members;
DROP TABLE IF EXISTS providers;
GO