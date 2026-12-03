"""Generate a fictional randomized offer test and a day-14 retention model."""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

out = Path(__file__).resolve().parent
rng = np.random.default_rng(137)
n = 18000
arms = np.tile(["Standard", "Deep discount", "Meal credit"], n//3)
rng.shuffle(arms)
subscribers = []
orders = []
for i, arm in enumerate(arms, 1):
    week = (i-1)//750
    source = rng.choice(["Search","Social","Referral"], p=[.40,.40,.20])
    intent = rng.normal() + .45*(source=="Referral")
    probability = 1/(1+np.exp(-(-1.2+intent+{"Standard":0,"Deep discount":.9,"Meal credit":.38}[arm])))
    converted = int(rng.random()<probability)
    subscribers.append((i, week, arm, source, converted))
    if not converted:
        continue
    initial = (0, 30, 12)[["Standard","Deep discount","Meal credit"].index(arm)]
    late = rng.random() < 1/(1+np.exp(-(.05 + .9*intent - .85*(arm=="Deep discount") + .45*(arm=="Meal credit"))))
    days = [0] + [d for d in range(7, 85, 7) if rng.random() < (.64 if d<=7 and intent>0 else (.36 if d<=7 else (.71 if late else .15))) and (d<63 or late)]
    for day in days:
        price = round(rng.normal(52, 6), 2)
        discount = initial if day==0 else 0
        refund = 8 if rng.random()<.04 else 0
        cost = round(rng.normal(31, 3), 2)
        orders.append((len(orders)+1, i, day, price, discount, refund, cost))
visits = pd.DataFrame(subscribers, columns="visitor_id signup_week offer source converted".split())
orders = pd.DataFrame(orders, columns="order_id visitor_id day gross offer_cost refund variable_cost".split())
assert visits.visitor_id.is_unique and orders.order_id.is_unique
assert orders.visitor_id.isin(visits.visitor_id).all()
assert np.array_equal(np.sort(orders.visitor_id.unique()), visits.loc[visits.converted.eq(1),"visitor_id"])
assert visits.groupby("offer").size().eq(n//3).all()
visits.to_csv(out/"visitors.csv", index=False)
orders.to_csv(out/"orders.csv", index=False)
with sqlite3.connect(":memory:") as db:
    visits.to_sql("visitors", db, index=False)
    orders.to_sql("orders", db, index=False)
    rows = pd.read_sql_query((out/"analysis.sql").read_text(), db)
assert len(rows)==n and rows.visitor_id.is_unique
assert np.isclose(rows.contribution.sum(), (orders.gross-orders.offer_cost-orders.refund-orders.variable_cost).sum())
observed = rows.groupby("offer").agg(assigned=("visitor_id","size"), signups=("converted","sum"),
    active_90=("retained","sum"), contribution=("contribution","sum"), signup_rate=("converted","mean"),
    active_per_visitor=("retained","mean"), contribution_per_visitor=("contribution","mean")).reset_index()
observed["retention_among_signups"] = observed.active_90/observed.signups
control = rows.loc[rows.offer.eq("Standard"),"contribution"]
for i, variant in observed.iterrows():
    if variant.offer == "Standard":
        continue
    values = rows.loc[rows.offer.eq(variant.offer),"contribution"]
    delta = values.mean()-control.mean()
    se = np.sqrt(values.var()/len(values)+control.var()/len(control))
    observed.loc[i,["delta_vs_standard","ci_low","ci_high"]] = [delta, delta-1.96*se, delta+1.96*se]
observed.to_csv(out/"experiment_metrics.csv", index=False)
rows.to_csv(out/"visitor_outcomes.csv", index=False)
train = rows.loc[rows.converted.eq(1)&rows.signup_week.lt(6)]
test = rows.loc[rows.converted.eq(1)&rows.signup_week.ge(19)].copy()
categorical = ["offer","source"]
numeric = ["early_orders","early_net_sales","early_refunds"]
columns = categorical+numeric
preprocess = ColumnTransformer([("categories", OneHotEncoder(handle_unknown="ignore"), categorical),
                                ("numeric",StandardScaler(),numeric)])
model = make_pipeline(preprocess, LogisticRegression(max_iter=500))
model.fit(train[columns], train.retained)
test["probability"] = model.predict_proba(test[columns])[:,1]
auc = roc_auc_score(test.retained,test.probability)
brier = brier_score_loss(test.retained,test.probability)
baseline = brier_score_loss(test.retained, np.repeat(train.retained.mean(), len(test)))
test["risk_quintile"] = pd.qcut(test.probability.rank(method="first",ascending=True),5, labels=[1,2,3,4,5])
test[["visitor_id","signup_week","offer","early_orders","retained","probability","risk_quintile"]].to_csv(out/"model_holdout_scores.csv",index=False)
test.groupby("risk_quintile",observed=True).agg(count=("retained","size"),actual=("retained","mean"),predicted=("probability","mean")).to_csv(out/"model_calibration.csv")
fig, axes = plt.subplots(1,3,figsize=(12,4))
for ax, col, title, percent in zip(axes,["signup_rate","active_per_visitor","contribution_per_visitor"],
                                      ["Signup rate","90-day active per visitor","90-day contribution per visitor"],[True,True,False]):
    ax.bar(observed.offer,observed[col]*(100 if percent else 1),color=["#ab5b42","#287454","#526b87"])
    ax.set_title(title,fontsize=10)
    ax.set_ylabel("%" if percent else "$")
    ax.tick_params(axis="x", labelrotation=20)
fig.tight_layout()
fig.savefig(out/"decision_chart.png",dpi=160)
winner = observed.loc[observed.contribution_per_visitor.idxmax()]
signup_winner = observed.loc[observed.signup_rate.idxmax()]
assert winner.offer != signup_winner.offer
(out/"analysis_summary.md").write_text(f"""# Intro offers and subscription retention

**Fictional scenario using generated data.** {len(visits):,} eligible visitors were randomized across Standard, Deep discount and Meal credit; {len(orders):,} meal orders resulted. Every cohort has a complete 90-day follow-up.

## Experiment decision

**Advance {winner.offer} to a confirmatory test.** {signup_winner.offer} led conversion ({signup_winner.signup_rate:.1%}). {winner.offer} led 90-day contribution at ${winner.contribution_per_visitor:.2f} per assigned visitor. Its estimated difference versus Standard was ${winner.delta_vs_standard:.2f} (95% unadjusted normal interval ${winner.ci_low:.2f} to ${winner.ci_high:.2f}). Use these exploratory pairwise intervals with care when selecting among arms.

The intention-to-treat denominator includes all assigned visitors, including people who never ordered. A signup is a paid initial order. A 90-day active subscriber had at least one order in days 63–89. Conditional retention among signups is descriptive since the offer affects who signs up. Contribution is gross less discounts, refunds and variable fulfillment costs, before fixed overhead and paid acquisition. It is a 90-day metric rather than lifetime value.

## Model

Logistic regression scores converted customers after day 14 for activity in days 63–89. Only features available before day 14 plus assignment and source are used. Training cohorts start in weeks 0–5 and holdout cohorts in weeks 19–23. The intervening weeks allow the training labels to mature before holdout scoring. Holdout AUC {auc:.3f}; Brier score {brier:.3f}; constant prevalence baseline Brier {baseline:.3f} (lower is better). Calibration is summarized by score quintile, with quintile 1 having the lowest predicted activity. Test outreach effects in a randomized follow-up before allocating CRM incentives using these scores.

## Dashboard and file dictionary

- visitors.csv, one row per eligible visitor. signup_week is the calendar week of assignment, even for nonconverters. offer and source are assignment and acquisition source. converted flags an initial order.
- orders.csv, one row per order. visitor_id joins visits. day is days from assignment. gross, offer_cost, refund, variable_cost are dollars.
- visitor_outcomes.csv, SQL-derived row per visitor. retained flags a qualifying order in days 63–89; early metrics use days 0–13; contribution uses days 0–89.
- experiment_metrics.csv, per-offer funnel totals and rates, margin, and intervals vs Standard. Empty intervals for Standard are intentional.
- model_holdout_scores.csv and model_calibration.csv contain holdout outcomes, probabilities and grouped calibration.
- decision_chart.png, summary chart.
- Rebuild with python generate_and_analyze.py after installing requirements.txt.
""",encoding="utf-8")
