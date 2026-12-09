# Claims Edit Savings Reconciliation (SQL Server)



## The problem



Payment integrity means making sure a health plan pays doctors and hospitals the right amount for the care they provide. It matters because overpayments cost US health plans billions of dollars every year. There are two ways to fight them. A code edit program reviews claims before they are paid and stops payments that are higher than they should be. When an overpayment still goes through, a recovery process finds it and gets the money back from the provider. Operations tracks this work in the claims system, while finance records the savings and recoveries in its own ledger, and the two don't always match because of timing, missed postings or manual errors. This project builds the SQL reporting behind both programs and a reconciliation that explains every difference between operations and finance.



> All data in this project is synthetic. The health plan, providers, members and claims are fictional.

