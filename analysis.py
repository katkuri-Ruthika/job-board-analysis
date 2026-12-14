"""Job board applications, July-September 2026. Run: python analysis.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import fisher_exact

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)


def section(title):
    print(f"\n=== {title} ===")


# ---------- 1. Load and clean ----------
raw = pd.read_csv(ROOT / "data" / "job-board-applications.csv")
section("Data cleaning")
print(f"Rows in file: {len(raw)}")

df = raw.drop_duplicates().copy()
print(f"Exact duplicate rows removed: {len(raw) - len(df)}")
assert df.application_id.is_unique, "an id repeats with different values"

clean_mode = df.work_mode.str.strip().str.lower().str.replace("-", "_")
print(f"work_mode labels standardised: {(clean_mode != df.work_mode).sum()}")
df["work_mode"] = clean_mode

print(f"Blank source set to 'unknown': {df.source.isna().sum()}")
df["source"] = df.source.fillna("unknown")

same_but_id = df.duplicated([c for c in df.columns if c != "application_id"], keep=False)
print(f"Rows identical except for id (kept): {same_but_id.sum()}")

# Consistency checks on the hiring funnel and value ranges
assert not ((df.interviewed == "yes") & (df.shortlisted == "no")).any()
assert not ((df.hired == "yes") & (df.interviewed == "no")).any()
assert df.steps_done.between(0, 4).all()
assert df.applied_on.between("2026-07-01", "2026-09-30").all()
assert (df.stipend_inr_month >= 0).all()
print(f"Rows analysed: {len(df)}")
df.to_csv(OUT / "applications_clean.csv", index=False)

df["is_hired"] = df.hired.eq("yes")
df["is_shortlisted"] = df.shortlisted.eq("yes")
df["all_4_steps"] = df.steps_done.eq(4)
df["pay"] = df.stipend_inr_month.gt(0).map({True: "paid", False: "unpaid"})
df["no_reply"] = df.days_to_first_reply.isna()
df["month"] = df.applied_on.str[:7]

# ---------- 2. Q1: hires per 100 applications by source ----------
section("Q1. Hires per 100 applications, by source")
q1 = df.groupby("source").is_hired.agg(applications="size", hires="sum")
q1["per_100"] = 100 * q1.hires / q1.applications
q1 = q1.sort_values("per_100", ascending=False)
print(q1.round(2))

print("\nReferral against each other source (Fisher exact p-value):")
ref = df[df.source == "referral"].is_hired
for other in ["email", "search", "college", "social"]:
    o = df[df.source == other].is_hired
    p = fisher_exact([[ref.sum(), (~ref).sum()], [o.sum(), (~o).sum()]])[1]
    print(f"  vs {other}: p = {p:.3f}")

by_role = df.groupby(["role_category", "source"]).is_hired.agg(applications="size", hires="sum")
by_role["per_100"] = 100 * by_role.hires / by_role.applications
by_role.round(2).to_csv(OUT / "q1_by_role.csv")
print("\nPer 100, by role:")
print(by_role.per_100.unstack().round(1))
print("\nHire counts, by role (note how small they are):")
print(by_role.hires.unstack(fill_value=0).astype(int))

# ---------- 3. Q2: finishing all 4 steps ----------
section("Q2. Shortlist rate: all 4 steps vs fewer")
q2 = df.groupby("all_4_steps").is_shortlisted.agg(applications="size", shortlisted="sum", rate="mean")
print(q2.round(4))
gap = q2.rate[True] - q2.rate[False]
print(f"Gap: {100 * gap:.1f} points, ratio: {q2.rate[True] / q2.rate[False]:.1f}x")
for col in ["steps_done", "role_category", "source", "pay"]:
    if col == "steps_done":
        print("\nShortlist rate by steps done:")
        print(df.groupby(col).is_shortlisted.mean().round(3))
    else:
        print(f"\nShortlist rate by {col}:")
        print(df.pivot_table(index=col, columns="all_4_steps", values="is_shortlisted").round(3))

# ---------- 4. Q3: reply speed, paid vs unpaid ----------
section("Q3. Replies: paid vs unpaid")
q3 = df.groupby("pay").agg(
    applications=("no_reply", "size"),
    never_replied=("no_reply", "sum"),
    never_replied_share=("no_reply", "mean"),
    median_days_if_replied=("days_to_first_reply", "median"),
    mean_days_if_replied=("days_to_first_reply", "mean"),
)
print(q3.round(3).T)
for days in [3, 7, 14]:
    share = df.days_to_first_reply.le(days).groupby(df.pay).mean()
    print(f"Replied within {days} days: paid {share.paid:.1%}, unpaid {share.unpaid:.1%}")
for col in ["role_category", "month", "source", "work_mode"]:
    print(f"\nShare never replied, by {col}:")
    print(df.pivot_table(index=col, columns="pay", values="no_reply").round(3))

# ---------- 5. Chart ----------
BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK})

fig, ax = plt.subplots(figsize=(9, 5.6), dpi=200)
fig.patch.set_facecolor(SURFACE)
ax.set_facecolor(SURFACE)
days = range(0, int(df.days_to_first_reply.max()) + 1)
for pay, colour, label in [("paid", BLUE, "Paid"), ("unpaid", ORANGE, "Unpaid")]:
    g = df[df.pay == pay]
    y = [100 * g.days_to_first_reply.le(d).mean() for d in days]
    ax.step(days, y, where="post", color=colour, lw=2.2, label=f"{label} (n={len(g)})")
    ax.text(days[-1] + 0.5, y[-1], f"{label}\n{100 - y[-1]:.0f}% never\nheard back",
            va="center", fontsize=9.5)
    ax.plot(7, y[7], "o", ms=8, color=colour, mec=SURFACE, mew=2)
    ax.annotate(f"{y[7]:.0f}% by day 7", (7, y[7]), xytext=(8, -14),
                textcoords="offset points", fontsize=9.5)

ax.set_xlim(0, days[-1])
ax.set_ylim(0, 100)
ax.set_xticks([0, 3, 7, 14, 21, 28])
ax.set_yticks(range(0, 101, 20), [f"{v}%" for v in range(0, 101, 20)])
ax.set_xlabel("Days since applying", color=MUTED)
ax.grid(axis="y", color=GRID, lw=0.8)
ax.set_axisbelow(True)
ax.tick_params(colors=MUTED, length=0)
for side in ["top", "right", "left"]:
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(GRID)
ax.legend(frameon=False, loc="lower right", fontsize=9.5)
fig.text(0.06, 0.94, "Unpaid roles reply later, and more often not at all",
         fontsize=15, fontweight="bold")
fig.text(0.06, 0.895, "Share of applications with a first reply, July to September 2026",
         fontsize=10.5, color=MUTED)
fig.subplots_adjust(left=0.08, right=0.85, top=0.84, bottom=0.11)
fig.savefig(OUT / "reply_speed_paid_vs_unpaid.png", facecolor=SURFACE)
print(f"\nChart and tables saved in: {OUT.name}/")
