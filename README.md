# Claims Edit Savings Reconciliation (SQL Server)



## The problem



Payment integrity means making sure a health plan pays doctors and hospitals the right amount for the care they provide. It matters because overpayments cost US health plans billions of dollars every year. There are two ways to fight them. A code edit program reviews claims before they are paid and stops payments that are higher than they should be. When an overpayment still goes through, a recovery process finds it and gets the money back from the provider. Operations tracks this work in the claims system, while finance records the savings and recoveries in its own ledger, and the two don't always match because of timing, missed postings or manual errors. This project builds the SQL reporting behind both programs and a reconciliation that explains every difference between operations and finance.



> All data in this project is synthetic. The health plan, providers, members and claims are fictional.


## How the data flows

```mermaid
flowchart LR
    subgraph S["Sources"]
        A1["Claims system"]
        A2["Finance ledger"]
    end
    subgraph D["Database (SQL Server)"]
        B1["3 reference tables"]
        B2["3 event tables"]
        B3["1 finance table"]
    end
    subgraph AN["Analysis (SQL)"]
        C1["Monthly reports"]
        C2["Data checks"]
        C3["Reconciliation"]
    end
    subgraph R["Reporting"]
        E1["Views"]
        E2["Dashboard"]
    end
    S --> D --> AN --> R
```

## The tables

```mermaid
flowchart LR
    DB["Database"] --> REF["Reference lists"]
    DB --> OPS["Operations events"]
    DB --> FIN["Finance system"]
    REF --> P["providers<br/>one doctor or clinic"]
    REF --> M["members<br/>one patient"]
    REF --> RU["edit_rules<br/>one rule"]
    OPS --> C["claims<br/>one bill"]
    OPS --> CE["claim_edits<br/>one rule catch"]
    OPS --> OP["overpayments<br/>one overpaid claim"]
    FIN --> FL["finance_ledger<br/>one accounting entry"]
```