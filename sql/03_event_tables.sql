USE ClaimsSavings;
GO


DROP TABLE IF EXISTS overpayments;
DROP TABLE IF EXISTS claim_edits;
DROP TABLE IF EXISTS claims;
GO



CREATE TABLE claims (
   claim_id INT PRIMARY KEY,
   member_id INT NOT NULL REFERENCES members(member_id),
   provider_id INT NOT NULL REFERENCES providers(provider_id),
   service_date DATE NOT NULL,
   received_date DATE NOT NULL,
   paid_date DATE NULL,
   billed_amount DECIMAL(12,2) NOT NULL,
   allowed_amount DECIMAL(12,2) NOT NULL,
   paid_amount DECIMAL(12,2) NOT NULL,
   claim_status VARCHAR(20) NOT NULL
   );
GO


CREATE TABLE claim_edits (
	claim_edit_id INT PRIMARY KEY,
	claim_id INT NOT NULL REFERENCES claims(claim_id),
	rule_id INT NOT NULL REFERENCES edit_rules(rule_id),
	edit_date DATE NOT NULL,
	edit_action VARCHAR(20) NOT NULL,
	savings_amount DECIMAL(12,2) NOT NULL CHECK(savings_amount >= 0),
	is_overturned BIT NOT NULL DEFAULT 0
	);
GO

CREATE TABLE overpayments (
	overpayment_id INT PRIMARY KEY,
	claim_id INT NOT NULL REFERENCES claims(claim_id),
	identified_date DATE NOT NULL,
	overpaid_amount DECIMAL(12,2) NOT NULL CHECK(overpaid_amount >0),
	recovered_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
	recovered_date DATE NULL,
	recovery_status VARCHAR(20) NOT NULL,
	CHECK (recovered_amount <= overpaid_amount)
	);
GO
