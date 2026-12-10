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


## Results

The dashboard has 4 pages, built by `scripts/make_charts.py` from the SQL views in `sql/10_views.sql`.

### Overview
![Overview](images/page0_overview.png)

| Area | Result | Target (assumed) | Status |
|---|---|---|---|
| Net edit savings | $388,473 | $390,000 ($30K × 13 months) | Close (−0.4%) |
| Recovery rate | 46.1% | 60% | Below (−13.9 pts) |
| Still to recover | $31,795 in 101 cases | — | 68% is over 6 months old |
| Ops vs finance gap | $13,523 (3.2% of savings) | 1% | Above tolerance |

### 1. Edit savings
![Edit savings](images/page1_savings.png)

AGE-PROC saves the most ($51.4K) but is also overturned the most on appeal (13.8%). The inactive rule MOD-59 still created 8 edits.

### 2. Overpayment recovery
![Recovery](images/page2_recovery.png)

Of $75,336 overpaid, $34,733 came back, $8,808 was written off and $31,795 is still open. 72 cases are open for more than 6 months.

### 3. Ops vs finance reconciliation
![Reconciliation](images/page3_reconciliation.png)

Finance is $13,522.87 below operations. The gap is 100% explained: 24 missing postings, 29 wrong amounts and 10 postings for unknown claims. 22 more postings were late (timing only).

> Targets are assumed for this demo. All data is synthetic.


## How to run

1. **Database (SSMS):** run `sql/01_create_database.sql`, then `02` to `05` (tables and data load), then `10_views.sql`.
2. **Python environment (PowerShell):** `python -m venv .venv`, then `.\.venv\Scripts\Activate.ps1`, then `python -m pip install -r requirements.txt`
3. **Connection:** set `SERVER` at the top of `scripts/make_charts.py` to your SQL Server name.
4. **Build the dashboard:** `python scripts\make_charts.py` saves the 4 PNG pages to `images/`.
5. **Shorter period (optional):** `python scripts\make_charts.py --start 2025-01-01 --end 2025-06-30`

Needs SQL Server 2019 or newer, ODBC Driver 18 for SQL Server and Python 3.10+.