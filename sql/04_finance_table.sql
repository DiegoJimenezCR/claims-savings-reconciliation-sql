USE ClaimsSavings;
GO

DROP TABLE IF EXISTS finance_ledger;
CREATE TABLE finance_ledger (
	ledger_id INT PRIMARY KEY,
	claim_id INT NOT NULL,
	entry_type VARCHAR(20) NOT NULL,
	amount DECIMAL(12,2) NOT NULL,
	posting_date DATE NOT NULL,
	accounting_period CHAR(7) NOT NULL
	);
GO