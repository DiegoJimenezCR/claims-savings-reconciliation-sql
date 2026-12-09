
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_DIR.mkdir(exist_ok=True)


def write_csv(filename, header, rows):
    path = OUTPUT_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"{filename}: {len(rows)} rows")


def make_providers(n=50):
    specialties = ["Family Medicine", "Cardiology", "Orthopedics", "Radiology",
                   "Dermatology", "Pediatrics", "Physical Therapy", "Laboratory"]
    states = ["FL", "TX", "GA", "NC", "AZ"]
    rows = []
    for i in range(1, n + 1):
        provider_name = f"Provider {i:03d} Medical Group"
        npi = str(1000000000 + i)
        specialty = random.choice(specialties)
        state = random.choice(states)
        rows.append([i, provider_name, npi, specialty, state])
    return rows


def make_members(n=500):
    first_names = ["Maria", "James", "Ana", "John", "Sofia",
                   "David", "Laura", "Carlos", "Emma", "Luis"]
    last_names = ["Smith", "Garcia", "Johnson", "Lopez", "Brown",
                  "Martinez", "Davis", "Rodriguez", "Wilson", "Moore"]
    states = ["FL", "TX", "GA", "NC", "AZ"]
    plan_types = ["HMO", "PPO", "EPO", "Medicare Advantage"]
    rows = []
    for i in range(1, n + 1):
        member_id = 100000 + i
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        date_of_birth = date(1940, 1, 1) + timedelta(days=random.randint(0, 30000))
        gender = random.choice(["F", "M"])
        state = random.choice(states)
        plan_type = random.choice(plan_types)
        rows.append([member_id, first_name, last_name, date_of_birth,
                     gender, state, plan_type])
    return rows


def make_edit_rules():
    rules = [
        ("NCCI-PTP", "NCCI procedure-to-procedure bundling", "Bundling"),
        ("MUE-UNITS", "Medically unlikely units exceeded", "Units"),
        ("DUP-CLAIM", "Exact duplicate claim", "Duplicate"),
        ("DUP-LINE", "Duplicate line on the same day", "Duplicate"),
        ("MOD-25", "Modifier 25 not supported", "Modifier"),
        ("MOD-59", "Modifier 59 misuse", "Modifier"),
        ("AGE-PROC", "Procedure not valid for member age", "Clinical"),
        ("GENDER-PROC", "Procedure not valid for member gender", "Clinical"),
        ("ASST-SURG", "Assistant surgeon not allowed", "Payment Policy"),
        ("GLOBAL-SURG", "Visit inside global surgery period", "Payment Policy"),
    ]
    rows = []
    for rule_id, (code, name, category) in enumerate(rules, start=1):
        effective_date = date(2023, 1, 1) + timedelta(days=30 * rule_id)
        is_active = 0 if code == "MOD-59" else 1
        rows.append([rule_id, code, name, category, effective_date, is_active])
    return rows


def make_claims(members, providers, n=5000):
    member_ids = [m[0] for m in members]
    provider_ids = [p[0] for p in providers]
    rows = []
    for i in range(1, n + 1):
        claim_id = 500000 + i
        member_id = random.choice(member_ids)
        provider_id = random.choice(provider_ids)
        service_date = date(2025, 1, 1) + timedelta(days=random.randint(0, 364))
        received_date = service_date + timedelta(days=random.randint(1, 30))
        billed_amount = round(random.uniform(100, 5000), 2)
        allowed_amount = round(billed_amount * random.uniform(0.4, 0.8), 2)
        claim_status = random.choices(["Paid", "Denied", "Pending"],
                                      weights=[85, 10, 5])[0]
        if claim_status == "Paid":
            paid_date = received_date + timedelta(days=random.randint(5, 45))
            paid_amount = allowed_amount
        else:
            paid_date = None
            paid_amount = 0
        rows.append([claim_id, member_id, provider_id, service_date,
                     received_date, paid_date, billed_amount,
                     allowed_amount, paid_amount, claim_status])
    return rows


def make_claim_edits(claims, edit_rules):
    active_rule_ids = [r[0] for r in edit_rules if r[5] == 1]
    rows = []
    edit_id = 0
    for claim in claims:
        claim_id = claim[0]
        received_date = claim[4]
        allowed_amount = claim[7]
        claim_status = claim[9]
        if claim_status == "Pending" or random.random() > 0.20:
            continue
        edit_id += 1
        if random.random() < 0.01:
            rule_id = 6  # MOD-59 is inactive: planted data-quality issue
        else:
            rule_id = random.choice(active_rule_ids)
        edit_date = received_date + timedelta(days=random.randint(0, 3))
        edit_action = random.choice(["Reduce", "Deny Line"])
        if edit_action == "Reduce":
            savings_amount = round(allowed_amount * random.uniform(0.05, 0.30), 2)
        else:
            savings_amount = round(allowed_amount * random.uniform(0.30, 0.60), 2)
        is_overturned = 1 if random.random() < 0.10 else 0
        rows.append([edit_id, claim_id, rule_id, edit_date, edit_action,
                     savings_amount, is_overturned])
    return rows


def make_overpayments(claims):
    rows = []
    overpayment_id = 0
    for claim in claims:
        claim_id = claim[0]
        paid_date = claim[5]
        paid_amount = claim[8]
        claim_status = claim[9]
        if claim_status != "Paid" or random.random() > 0.05:
            continue
        overpayment_id += 1
        identified_date = paid_date + timedelta(days=random.randint(30, 120))
        overpaid_amount = round(paid_amount * random.uniform(0.05, 0.40), 2)
        recovery_status = random.choices(
            ["Open", "Partial", "Recovered", "Written Off"],
            weights=[30, 20, 40, 10])[0]
        if recovery_status == "Recovered":
            recovered_amount = overpaid_amount
        elif recovery_status == "Partial":
            recovered_amount = round(overpaid_amount * random.uniform(0.20, 0.80), 2)
        else:
            recovered_amount = 0
        if recovered_amount > 0:
            recovered_date = identified_date + timedelta(days=random.randint(15, 60))
        else:
            recovered_date = None
        rows.append([overpayment_id, claim_id, identified_date, overpaid_amount,
                     recovered_amount, recovered_date, recovery_status])
    return rows


def make_finance_ledger(claim_edits, overpayments):
    rows = []
    planted = {"missing": 0, "wrong_amount": 0, "late_month": 0, "unknown_claim": 0}  # NEW

    def post(claim_id, entry_type, amount, posting_date):
        ledger_id = len(rows) + 1
        accounting_period = posting_date.strftime("%Y-%m")
        rows.append([ledger_id, claim_id, entry_type, amount,
                     posting_date, accounting_period])

    for edit in claim_edits:
        claim_id = edit[1]
        edit_date = edit[3]
        savings_amount = edit[5]
        is_overturned = edit[6]
        posting_date = edit_date + timedelta(days=random.randint(1, 10))

        roll = random.random()                                                       # NEW
        if roll < 0.03:                                                              # NEW
            planted["missing"] += 1                                                  # NEW
            continue                                                                 # NEW
        elif roll < 0.06:                                                            # NEW
            planted["wrong_amount"] += 1                                             # NEW
            savings_amount = round(savings_amount * random.uniform(0.80, 0.95), 2)   # NEW
        elif roll < 0.09:                                                            # NEW
            planted["late_month"] += 1                                               # NEW
            posting_date = posting_date + timedelta(days=random.randint(35, 60))     # NEW

        post(claim_id, "Edit Savings", savings_amount, posting_date)
        if is_overturned == 1:
            reversal_date = posting_date + timedelta(days=random.randint(20, 60))
            post(claim_id, "Reversal", -savings_amount, reversal_date)

    for op in overpayments:
        claim_id = op[1]
        recovered_amount = op[4]
        recovered_date = op[5]
        if recovered_amount > 0:
            posting_date = recovered_date + timedelta(days=random.randint(0, 5))
            post(claim_id, "Recovery", recovered_amount, posting_date)

    for k in range(1, 11):                                                           # NEW
        unknown_claim_id = 900000 + k                                                # NEW
        posting_date = date(2025, random.randint(1, 12), random.randint(1, 28))      # NEW
        amount = round(random.uniform(50, 500), 2)                                   # NEW
        post(unknown_claim_id, "Edit Savings", amount, posting_date)                 # NEW
        planted["unknown_claim"] += 1                                                # NEW

    print("Planted mismatches:", planted)                                            # NEW
    return rows





if __name__ == "__main__":
    print("Writing CSV files to:", OUTPUT_DIR)

    providers = make_providers()
    write_csv("providers.csv",
              ["provider_id", "provider_name", "npi", "specialty", "state"],
              providers)




    members = make_members()
    write_csv("members.csv",
              ["member_id", "first_name", "last_name", "date_of_birth",
               "gender", "state", "plan_type"],
              members)



    
    edit_rules = make_edit_rules()
    write_csv("edit_rules.csv",
              ["rule_id", "rule_code", "rule_name", "rule_category",
               "effective_date", "is_active"],
              edit_rules)



    
    claims = make_claims(members, providers)
    write_csv("claims.csv",
              ["claim_id", "member_id", "provider_id", "service_date",
               "received_date", "paid_date", "billed_amount",
               "allowed_amount", "paid_amount", "claim_status"],
              claims)





    claim_edits = make_claim_edits(claims, edit_rules)
    write_csv("claim_edits.csv",
              ["claim_edit_id", "claim_id", "rule_id", "edit_date",
               "edit_action", "savings_amount", "is_overturned"],
              claim_edits)






    overpayments = make_overpayments(claims)
    write_csv("overpayments.csv",
              ["overpayment_id", "claim_id", "identified_date",
               "overpaid_amount", "recovered_amount", "recovered_date",
               "recovery_status"],
              overpayments)





    finance_ledger = make_finance_ledger(claim_edits, overpayments)
    write_csv("finance_ledger.csv",
              ["ledger_id", "claim_id", "entry_type", "amount",
               "posting_date", "accounting_period"],
              finance_ledger)