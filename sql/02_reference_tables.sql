USE ClaimsSavings;
GO

DROP TABLE IF EXISTS providers;
CREATE TABLE providers ( 
   provider_id INT PRIMARY KEY,
   provider_name VARCHAR(100) NOT NULL,
   npi CHAR(10) NOT NULL UNIQUE,
   specialty VARCHAR(50) NOT NULL,
   state CHAR(2) NOT NULL
   );
GO


DROP TABLE IF EXISTS members;
CREATE TABLE members (
   member_id INT PRIMARY KEY,
   first_name VARCHAR(50) NOT NULL,
   last_name VARCHAR(50) NOT NULL,
   date_of_birth DATE NOT NULL,
   gender CHAR(1) NOT NULL,
   state CHAR(2) NOT NULL,
   plan_type VARCHAR(20) NOT NULL
   );
GO


DROP TABLE IF EXISTS edit_rules;
CREATE TABLE edit_rules (
   rule_id INT PRIMARY KEY,
   rule_code VARCHAR(20) NOT NULL UNIQUE,
   rule_name VARCHAR(100) NOT NULL,
   rule_category VARCHAR(30) NOT NULL,
   effective_date DATE NOT NULL,
   is_active BIT NOT NULL DEFAULT 1
   );
GO








