import argparse
from datetime import date
from pathlib import Path

import pyodbc
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

SERVER = r"DIEGO_JIMENEZ\SQLEXPRESS"
DATABASE = "ClaimsSavings"

CONN_STR = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

# Targets are assumed for this demo (no real business targets exist)
SAVINGS_TARGET_PER_MONTH = 30000
RECOVERY_TARGET = 0.60
GAP_TOLERANCE = 0.01

# Output folder and colors
IMAGES_DIR = Path(__file__).resolve().parent.parent / "images"
DARK = "#1a1a1a"
GREY = "#666666"
GREEN = "#1a9641"
AMBER = "#d97706"
RED = "#d7191c"
BLUE = "#2b7bba"
LIGHT_BLUE = "#cfe3f3"
ORANGE = "#e66101"
LIGHT_GREY = "#aaaaaa"
BACKGROUND = "#f8f8f8"
OVERTURN_ALERT = 0.12   # rules overturned this often or more are shown in red


def read_sql(query, params=()):
    conn = pyodbc.connect(CONN_STR)
    cursor = conn.cursor()
    cursor.execute(query, params)
    columns = [col[0] for col in cursor.description]
    rows = [tuple(row) for row in cursor.fetchall()]
    conn.close()
    return pd.DataFrame.from_records(rows, columns=columns, coerce_float=True)


def parse_args():
    parser = argparse.ArgumentParser(description="Build the dashboard PNG pages.")
    parser.add_argument("--start", type=date.fromisoformat, default=date(2025, 1, 1),
                        help="First day of a month (YYYY-MM-DD)")
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026, 6, 30),
                        help="Last day of the period (YYYY-MM-DD)")
    return parser.parse_args()


def load_data(start, end):
    p = (start, end)
    data = {}
    data["as_of"] = read_sql("SELECT as_of_date FROM dbo.vw_data_as_of;")["as_of_date"][0]
    data["savings"] = read_sql(
        "SELECT * FROM dbo.vw_savings_by_month "
        "WHERE edit_month BETWEEN ? AND ? ORDER BY edit_month;", p)
    data["rules"] = read_sql(
        "SELECT * FROM dbo.vw_savings_by_rule_month "
        "WHERE edit_month BETWEEN ? AND ?;", p)
    data["cases"] = read_sql(
        "SELECT * FROM dbo.vw_recovery_cases "
        "WHERE identified_month BETWEEN ? AND ?;", p)
    data["issues"] = read_sql(
        "SELECT * FROM dbo.vw_reconciliation_issues "
        "WHERE issue_month BETWEEN ? AND ?;", p)
    # Control check on ALL data (no date filter): do the issues explain the whole gap?
    data["control_gap"] = read_sql(
        "SELECT difference FROM dbo.vw_ops_vs_finance "
        "WHERE entry_type = 'Edit Savings';")["difference"][0]
    data["control_issues"] = read_sql(
        "SELECT SUM(gap_effect) AS total FROM dbo.vw_reconciliation_issues;")["total"][0]
    return data


def compute_kpis(data):
    savings = data["savings"]
    cases = data["cases"]
    issues = data["issues"]

    net = savings["net_savings"].sum()
    target = SAVINGS_TARGET_PER_MONTH * len(savings)

    recovery_rate = cases["recovered_amount"].sum() / cases["overpaid_amount"].sum()

    open_cases = cases[cases["recovery_status"].isin(["Open", "Partial"])]

    gap = issues["gap_effect"].sum()
    gap_pct = gap / savings["gross_savings"].sum()

    return {
        "net_savings": net,
        "savings_target": target,
        "savings_vs_target": net / target - 1,
        "recovery_rate": recovery_rate,
        "still_to_recover": open_cases["open_amount"].sum(),
        "open_case_count": len(open_cases),
        "gap": gap,
        "gap_pct": gap_pct,
    }


def money(x):
    return f"${x:,.0f}"


def money2(x):
    return f"${x:,.2f}"


def save_page(fig, filename):
    IMAGES_DIR.mkdir(exist_ok=True)
    path = IMAGES_DIR / filename
    fig.savefig(path, dpi=120, facecolor=BACKGROUND)
    plt.close(fig)
    print(f"Saved {path}")


def draw_header(fig, title, subtitle, start, end, as_of):
    fig.text(0.04, 0.93, title, fontsize=28, weight="bold", color=DARK)
    fig.text(0.04, 0.885, subtitle, fontsize=14, color=GREY)
    fig.text(0.96, 0.94, f"Period: {start:%b %Y} - {end:%b %Y}",
             fontsize=13, color=DARK, ha="right")
    fig.text(0.96, 0.905, f"Data as of {as_of:%d %b %Y}",
             fontsize=13, color=DARK, ha="right", weight="bold")


def draw_card(fig, x, y, label, value, note, note_color):
    ax = fig.add_axes([x, y, 0.21, 0.17])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_facecolor("white")
    for spine in ax.spines.values():
        spine.set_color("#dddddd")
    ax.text(0.06, 0.75, label, fontsize=14, color=GREY, transform=ax.transAxes)
    ax.text(0.06, 0.38, value, fontsize=30, weight="bold", color=DARK, transform=ax.transAxes)
    ax.text(0.06, 0.12, note, fontsize=12, color=note_color, transform=ax.transAxes)


def draw_verdict(fig, y, title, text, color, page_label):
    ax = fig.add_axes([0.04, y, 0.92, 0.12])
    ax.set_xlim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_facecolor("white")
    for spine in ax.spines.values():
        spine.set_color("#dddddd")
    ax.axvspan(0, 0.006, color=color)
    ax.text(0.025, 0.62, title, fontsize=16, weight="bold", color=DARK, transform=ax.transAxes)
    ax.text(0.025, 0.25, text, fontsize=13, color=DARK, transform=ax.transAxes)
    ax.text(0.985, 0.62, page_label, fontsize=13, color="#1f6fd1", ha="right",
            transform=ax.transAxes)


def page0_verdicts(data, kpis):
    # 1. Savings: best rule and highest overturn rate
    rules = data["rules"].groupby("rule_code")[
        ["edit_count", "overturned_count", "net_savings"]].sum()
    rules["overturn_rate"] = rules["overturned_count"] / rules["edit_count"]
    top_rule = rules["net_savings"].idxmax()
    risky_rule = rules["overturn_rate"].idxmax()
    diff = kpis["savings_vs_target"]
    if diff >= 0:
        status = "On target"
    elif diff >= -0.05:
        status = "Close to target"
    else:
        status = "Below target"
    top_amount = money(rules.loc[top_rule, "net_savings"])
    risky_rate = rules.loc[risky_rule, "overturn_rate"]
    if top_rule == risky_rule:
        rule_text = (f"{top_rule} saves the most ({top_amount}) and is also "
                     f"overturned the most ({risky_rate:.1%} of its edits).")
    else:
        rule_text = (f"{top_rule} saves the most ({top_amount}); {risky_rule} is "
                     f"overturned the most ({risky_rate:.1%} of its edits).")
    savings_text = f"{status} ({diff:+.1%}). {rule_text}"

    # 2. Recovery: how much of the open money is old
    cases = data["cases"]
    old = cases[cases["days_open"] > 180]["open_amount"].sum()
    old_share = old / kpis["still_to_recover"]
    recovery_text = (f"{kpis['recovery_rate']:.1%} of overpaid money came back. "
                     f"{money(kpis['still_to_recover'])} is still open, and "
                     f"{old_share:.0%} of it is over 6 months old.")

    # 3. Reconciliation: count issues by type
    counts = data["issues"]["issue_type"].value_counts()
    direction = "below" if kpis["gap"] > 0 else "above"
    recon_text = (f"Finance is {money(abs(kpis['gap']))} {direction} operations. "
                  f"{counts.get('Missing in finance', 0)} missing postings, "
                  f"{counts.get('Wrong amount', 0)} wrong amounts, "
                  f"{counts.get('Unknown claim', 0)} unknown claims; "
                  f"{counts.get('Late posting', 0)} more were posted late.")
    return savings_text, recovery_text, recon_text


def make_page0(data, kpis, start, end):
    fig = plt.figure(figsize=(16, 9), facecolor=BACKGROUND)
    draw_header(fig, "Claims Savings & Reconciliation",
                "How is payment integrity doing? Edit savings, overpayment recovery "
                "and finance reconciliation",
                start, end, data["as_of"])

    # Card 1: net savings vs target
    diff = kpis["savings_vs_target"]
    if diff >= 0:
        color = GREEN
    elif diff >= -0.05:
        color = AMBER
    else:
        color = RED
    arrow = "▲" if diff >= 0 else "▼"
    draw_card(fig, 0.04, 0.64, "Net edit savings", money(kpis["net_savings"]),
              f"{arrow} {abs(diff):.1%} vs {money(kpis['savings_target'])} target", color)

    # Card 2: recovery rate vs target
    pts = (kpis["recovery_rate"] - RECOVERY_TARGET) * 100
    draw_card(fig, 0.2733, 0.64, "Recovery rate", f"{kpis['recovery_rate']:.1%}",
              f"{'▲' if pts >= 0 else '▼'} {abs(pts):.1f} pts vs {RECOVERY_TARGET:.0%} target",
              GREEN if pts >= 0 else RED)

    # Card 3: money still to recover
    draw_card(fig, 0.5066, 0.64, "Still to recover", money(kpis["still_to_recover"]),
              f"{kpis['open_case_count']} open or partial cases", GREY)

    # Card 4: ops vs finance gap
    ok = kpis["gap_pct"] <= GAP_TOLERANCE
    draw_card(fig, 0.74, 0.64, "Ops vs finance gap", money(kpis["gap"]),
              f"{kpis['gap_pct']:.1%} of savings vs {GAP_TOLERANCE:.0%} tolerance",
              GREEN if ok else RED)

    # Verdict rows: one per area, color = status
    savings_text, recovery_text, recon_text = page0_verdicts(data, kpis)
    draw_verdict(fig, 0.42, "1. Edit savings", savings_text, color, "See page 1 →")
    draw_verdict(fig, 0.27, "2. Recovery", recovery_text,
                 GREEN if pts >= 0 else RED, "See page 2 →")
    draw_verdict(fig, 0.12, "3. Reconciliation", recon_text,
                 GREEN if ok else RED, "See page 3 →")

    # Footer: glossary
    fig.text(0.04, 0.04,
             "Net edit savings = savings from claim edits minus edits overturned on appeal  ·  "
             "Recovery rate = recovered ÷ overpaid  ·  Gap = edit savings not matching the finance ledger",
             fontsize=10, color=GREY)
    fig.text(0.04, 0.015,
             "Synthetic data  ·  Targets are assumed for this demo  ·  "
             "Bar color: green = on track, amber = close, red = needs attention",
             fontsize=10, color=GREY)

    save_page(fig, "page0_overview.png")


def style_chart(ax, title, subtitle):
    ax.set_title(f"{title}\n", loc="left", fontsize=15, weight="bold", color=DARK)
    ax.text(0, 1.02, subtitle, fontsize=11, color=GREY, transform=ax.transAxes)
    ax.set_facecolor("white")
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=GREY)
    ax.set_axisbelow(True)


def draw_action(fig, text):
    fig.text(0.04, 0.075, f"Action:  {text}", fontsize=12.5, color=DARK,
             bbox=dict(facecolor="#e8f1fb", edgecolor="none", boxstyle="round,pad=0.6"))


def make_page1(data, kpis, start, end):
    savings = data["savings"].copy()
    savings["edit_month"] = pd.to_datetime(savings["edit_month"])

    rules = data["rules"].groupby(["rule_code", "is_active"], as_index=False)[
        ["edit_count", "overturned_count", "net_savings"]].sum()
    rules["overturn_rate"] = rules["overturned_count"] / rules["edit_count"]
    rules = rules.sort_values("net_savings")

    fig = plt.figure(figsize=(16, 9), facecolor=BACKGROUND)
    draw_header(fig, "1 · Edit savings",
                "Are code edits saving money, and do the savings hold after appeals?",
                start, end, data["as_of"])

    # Card 1: net savings vs target (same as page 0)
    diff = kpis["savings_vs_target"]
    if diff >= 0:
        color = GREEN
    elif diff >= -0.05:
        color = AMBER
    else:
        color = RED
    draw_card(fig, 0.04, 0.68, "Net edit savings", money(kpis["net_savings"]),
              f"{'▲' if diff >= 0 else '▼'} {abs(diff):.1%} vs "
              f"{money(kpis['savings_target'])} target", color)

    # Card 2: savings lost to appeals
    edits = savings["edit_count"].sum()
    overturned = savings["overturned_count"].sum()
    draw_card(fig, 0.2733, 0.68, "Lost to appeals", money(savings["lost_savings"].sum()),
              f"{overturned} of {edits} edits overturned ({overturned / edits:.1%})", GREY)

    # Card 3: latest month vs the month before
    last = savings.iloc[-1]
    prev = savings.iloc[-2]
    change = last["net_savings"] / prev["net_savings"] - 1
    draw_card(fig, 0.5066, 0.68, f"Latest month ({last['edit_month']:%b %y})",
              money(last["net_savings"]),
              f"{'▲' if change >= 0 else '▼'} {abs(change):.1%} vs {prev['edit_month']:%b %y}",
              GREEN if change >= 0 else RED)

    # Card 4: inactive rules that still create edits
    inactive = rules[rules["is_active"] == 0]
    if len(inactive) > 0:
        draw_card(fig, 0.74, 0.68, "Inactive rule still firing",
                  ", ".join(inactive["rule_code"]),
                  f"{inactive['edit_count'].sum()} edits · "
                  f"{money(inactive['net_savings'].sum())} net", RED)
    else:
        draw_card(fig, 0.74, 0.68, "Inactive rule still firing", "None",
                  "all edits come from active rules", GREEN)

    # Chart A: net savings by month vs target
    ax = fig.add_axes([0.06, 0.2, 0.40, 0.37])
    ax.fill_between(savings["edit_month"], savings["net_savings"], savings["gross_savings"],
                    color=LIGHT_BLUE, label="Lost to appeals")
    ax.plot(savings["edit_month"], savings["net_savings"], color=BLUE, linewidth=2.5,
            marker="o", label="Net savings")
    ax.axhline(SAVINGS_TARGET_PER_MONTH, color=GREY, linestyle="--", linewidth=1.5,
               label="$30K target")
    ax.set_xticks(savings["edit_month"])
    ax.set_xticklabels([f"{m:%b}\n{m:%y}" for m in savings["edit_month"]], fontsize=10)
    ax.set_ylim(0, savings["gross_savings"].max() * 1.15)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, pos: f"${v / 1000:.0f}K"))
    ax.grid(axis="y", color="#eeeeee")
    ax.legend(loc="lower right", fontsize=10, frameon=False)
    style_chart(ax, "A  Net savings by month vs target",
                "Net edit savings by edit month · shaded band = savings lost to appeals")

    # Chart B: savings by rule, label = overturn rate
    ax = fig.add_axes([0.62, 0.2, 0.34, 0.37])
    ax.barh(rules["rule_code"], rules["net_savings"], color=BLUE)
    for i, row in enumerate(rules.itertuples()):
        alert = row.overturn_rate >= OVERTURN_ALERT
        ax.text(row.net_savings + 600, i,
                f"${row.net_savings / 1000:.1f}K · {row.overturn_rate:.1%}",
                va="center", fontsize=10,
                color=RED if alert else DARK, weight="bold" if alert else "normal")
    ax.set_xlim(0, rules["net_savings"].max() * 1.35)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, pos: f"${v / 1000:.0f}K"))
    ax.grid(axis="x", color="#eeeeee")
    style_chart(ax, "B  Which rules drive savings and appeals",
                f"Net savings by rule · label = % of edits overturned "
                f"(red = {OVERTURN_ALERT:.0%} or more)")

    # Action line, built from the data
    risky = rules[rules["overturn_rate"] >= OVERTURN_ALERT]
    risky = risky[risky["is_active"] == 1].sort_values("net_savings", ascending=False)
    actions = []
    if len(risky) > 0:
        actions.append(f"review {', '.join(risky['rule_code'])} with the clinical team "
                       f"({OVERTURN_ALERT:.0%}+ overturned)")
    if len(inactive) > 0:
        actions.append(f"turn off inactive {', '.join(inactive['rule_code'])}")
    if change < 0:
        actions.append(f"check why savings fell in {last['edit_month']:%b %y}")
    draw_action(fig, "; ".join(actions) + "." if actions else "no action needed.")

    fig.text(0.04, 0.02, "Synthetic data  ·  Targets are assumed for this demo  ·  "
             "Net edit savings = savings from claim edits minus edits overturned on appeal",
             fontsize=10, color=GREY)
    save_page(fig, "page1_savings.png")


def make_page2(data, kpis, start, end):
    cases = data["cases"]
    open_cases = cases[cases["recovery_status"].isin(["Open", "Partial"])]
    overpaid = cases["overpaid_amount"].sum()
    recovered = cases["recovered_amount"].sum()
    written_off = cases["written_off_amount"].sum()
    still_open = kpis["still_to_recover"]

    fig = plt.figure(figsize=(16, 9), facecolor=BACKGROUND)
    draw_header(fig, "2 · Overpayment recovery",
                "How much overpaid money comes back, and which cases should we chase first?",
                start, end, data["as_of"])

    # Card 1: total overpaid
    draw_card(fig, 0.04, 0.68, "Overpaid", money(overpaid),
              f"{len(cases)} cases found", GREY)

    # Card 2: recovery rate vs target (same as page 0)
    pts = (kpis["recovery_rate"] - RECOVERY_TARGET) * 100
    draw_card(fig, 0.2733, 0.68, "Recovery rate", f"{kpis['recovery_rate']:.1%}",
              f"{'▲' if pts >= 0 else '▼'} {abs(pts):.1f} pts vs {RECOVERY_TARGET:.0%} target",
              GREEN if pts >= 0 else RED)

    # Card 3: money still to recover
    draw_card(fig, 0.5066, 0.68, "Still to recover", money(still_open),
              f"{kpis['open_case_count']} open or partial cases", GREY)

    # Card 4: open money older than 6 months
    old_cases = open_cases[open_cases["days_open"] > 180]
    old_amount = old_cases["open_amount"].sum()
    old_share = old_amount / still_open
    draw_card(fig, 0.74, 0.68, "Open over 6 months", money(old_amount),
              f"{old_share:.0%} of the money still open",
              RED if old_share > 0.5 else GREY)

    # Chart A: waterfall, overpaid -> recovered -> written off -> still open
    ax = fig.add_axes([0.06, 0.2, 0.40, 0.37])
    labels = ["Overpaid", "Recovered", "Written off", "Still open"]
    heights = [overpaid, recovered, written_off, still_open]
    bottoms = [0, overpaid - recovered, overpaid - recovered - written_off, 0]
    colors = [BLUE, GREEN, LIGHT_GREY, ORANGE]
    ax.bar(labels, heights, bottom=bottoms, color=colors, width=0.6)
    for i in range(len(labels)):
        ax.text(i, bottoms[i] + heights[i] + overpaid * 0.015, f"${heights[i] / 1000:.1f}K",
                ha="center", fontsize=11, color=DARK)
    for i in range(len(labels) - 1):
        level = bottoms[i] if i > 0 else heights[0]
        ax.plot([i + 0.3, i + 0.7], [level, level], color=GREY, linewidth=1)
    ax.set_ylim(0, overpaid * 1.12)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, pos: f"${v / 1000:.0f}K"))
    ax.grid(axis="y", color="#eeeeee")
    style_chart(ax, "A  Where the overpaid money went",
                "Overpaid amount split into recovered, written off and still open")

    # Chart B: age of the money still open
    ax = fig.add_axes([0.62, 0.2, 0.34, 0.37])
    buckets = ["0-90 days", "91-180 days", "181-365 days", "Over 1 year"]
    aging = open_cases.groupby("age_bucket").agg(
        amount=("open_amount", "sum"), cases=("overpayment_id", "count"))
    aging = aging.reindex(buckets, fill_value=0).iloc[::-1]
    bar_colors = [RED if b in ["181-365 days", "Over 1 year"] else BLUE for b in aging.index]
    ax.barh(aging.index, aging["amount"], color=bar_colors, height=0.6)
    for i, (amount, n) in enumerate(zip(aging["amount"], aging["cases"])):
        ax.text(amount + aging["amount"].max() * 0.015, i, f"{money(amount)} · {n} cases",
                va="center", fontsize=11, color=DARK)
    ax.set_xlim(0, aging["amount"].max() * 1.4)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, pos: f"${v / 1000:.0f}K"))
    ax.grid(axis="x", color="#eeeeee")
    style_chart(ax, "B  How old is the money still open?",
                f"Open + partial balance by age (as of {data['as_of']:%d %b %Y}) "
                f"· red = over 6 months")

    # Action line
    draw_action(fig, f"chase the {len(old_cases)} cases open over 6 months first "
                     f"({money(old_amount)}, oldest first); they are the most likely "
                     f"to become write-offs.")

    fig.text(0.04, 0.02, "Synthetic data  ·  Targets are assumed for this demo  ·  "
             "Recovery rate = recovered ÷ overpaid  ·  Partial cases count in both "
             "recovered and still open", fontsize=10, color=GREY)
    save_page(fig, "page2_recovery.png")


def make_page3(data, kpis, start, end):
    issues = data["issues"]
    ops = data["savings"]["gross_savings"].sum()
    gap = kpis["gap"]
    finance = ops - gap

    fig = plt.figure(figsize=(16, 9), facecolor=BACKGROUND)
    draw_header(fig, "3 · Ops vs finance reconciliation",
                "Does finance match operations, and what explains every dollar of the difference?",
                start, end, data["as_of"])

    # Cards 1-3: the two totals and the gap
    draw_card(fig, 0.04, 0.68, "Ops edit savings", money2(ops), "claims system", GREY)
    draw_card(fig, 0.2733, 0.68, "Finance postings", money2(finance),
              "finance_ledger, Edit Savings", GREY)
    ok = kpis["gap_pct"] <= GAP_TOLERANCE
    draw_card(fig, 0.5066, 0.68, "Gap", money2(gap),
              f"{kpis['gap_pct']:.1%} of savings vs {GAP_TOLERANCE:.0%} tolerance",
              GREEN if ok else RED)

    # Card 4: control check on all data
    unexplained = round(data["control_gap"] - data["control_issues"], 2)
    explained = data["control_issues"] / data["control_gap"]
    draw_card(fig, 0.74, 0.68, "Gap explained (all data)", f"{explained:.0%}",
              f"{money2(abs(unexplained))} left unexplained",
              GREEN if abs(unexplained) < 0.01 else RED)

    # Chart A: bridge from ops to finance
    effect = issues.groupby("issue_type")["gap_effect"].sum()
    counts = issues["issue_type"].value_counts()
    steps = ["Missing in finance", "Wrong amount", "Unknown claim"]
    short = {"Missing in finance": "Missing", "Wrong amount": "Wrong amt",
             "Unknown claim": "Unknown"}

    labels = ["Ops\nsavings"]
    bottoms = [0]
    heights = [ops]
    colors = [BLUE]
    level = ops
    for step in steps:
        change = -effect.get(step, 0)          # gap_effect > 0 lowers finance
        labels.append(f"{short[step]}\n({counts.get(step, 0)})")
        bottoms.append(min(level, level + change))
        heights.append(abs(change))
        colors.append(GREEN if change > 0 else RED)
        level = level + change
    labels.append("Finance\npostings")
    bottoms.append(0)
    heights.append(finance)
    colors.append(BLUE)

    ax = fig.add_axes([0.06, 0.2, 0.40, 0.37])
    ax.bar(range(len(labels)), heights, bottom=bottoms, color=colors, width=0.6)
    values = [ops] + [-effect.get(st, 0) for st in steps] + [finance]
    for i, value in enumerate(values):
        if i in (0, len(values) - 1):
            text = money(value)
        else:
            text = f"{'+' if value > 0 else '-'}{money(abs(value))}"
        ax.text(i, bottoms[i] + heights[i] + (ops - finance) * 0.03, text,
                ha="center", fontsize=11, color=DARK)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=10)
    low = min(finance, min(bottoms[1:-1])) - gap * 0.8
    ax.set_ylim(low, ops + gap * 0.4)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, pos: f"${v / 1000:.0f}K"))
    ax.grid(axis="y", color="#eeeeee")
    style_chart(ax, "A  Bridge from operations to finance",
                "Each bar moves the total · the axis does not start at $0, "
                "so the small steps are visible")

    # Chart B: what finance must fix
    order = ["Missing in finance", "Wrong amount", "Late posting", "Unknown claim"]
    fixes = issues.groupby("issue_type")["fix_action"].first()
    table = pd.DataFrame({"count": counts.reindex(order, fill_value=0),
                          "fix": fixes.reindex(order, fill_value="-")}).iloc[::-1]
    ax = fig.add_axes([0.62, 0.2, 0.34, 0.37])
    bar_colors = [LIGHT_GREY if t == "Late posting" else BLUE for t in table.index]
    ax.barh(table.index, table["count"], color=bar_colors, height=0.6)
    for i, (n, fix) in enumerate(zip(table["count"], table["fix"])):
        note = " (timing, $0 effect)" if table.index[i] == "Late posting" else ""
        ax.text(n + table["count"].max() * 0.015, i, f"{n} · {fix}{note}",
                va="center", fontsize=11, color=DARK)
    ax.set_xlim(0, table["count"].max() * 1.6)
    ax.grid(axis="x", color="#eeeeee")
    style_chart(ax, "B  What finance must fix",
                "Ledger issues by type and the fix each one needs · grey = timing only")

    # Action line
    draw_action(fig, f"post the {counts.get('Missing in finance', 0)} missing entries, "
                     f"correct the {counts.get('Wrong amount', 0)} wrong amounts, investigate "
                     f"the {counts.get('Unknown claim', 0)} unknown claims → gap goes to $0. "
                     f"Shorten the posting cycle ({counts.get('Late posting', 0)} late).")

    fig.text(0.04, 0.02, "Synthetic data  ·  Targets are assumed for this demo  ·  "
             "Late = posted more than 30 days after the edit  ·  "
             "Finance postings = ops savings minus the gap", fontsize=10, color=GREY)
    save_page(fig, "page3_reconciliation.png")


if __name__ == "__main__":
    args = parse_args()
    data = load_data(args.start, args.end)
    kpis = compute_kpis(data)
    make_page0(data, kpis, args.start, args.end)
    make_page1(data, kpis, args.start, args.end)
    make_page2(data, kpis, args.start, args.end)
    make_page3(data, kpis, args.start, args.end)