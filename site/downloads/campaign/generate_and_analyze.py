"""Generate fictional geography, campaign assignment and order data, then analyze them."""
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out = Path(__file__).resolve().parent
rng = np.random.default_rng(239)
channels = ["Brand site", "Marketplace", "Retail partner"]
markets = []
orders = []
for pair in range(40):
    treated_slot = rng.integers(2)
    shared_demand = rng.uniform(55, 135)
    for slot in range(2):
        market = f"M{pair:02}{slot}"
        treated = int(slot == treated_slot)
        markets.append((market, pair, treated, 5000 * treated))
        local_demand = shared_demand * rng.uniform(.91, 1.09)
        for week in range(16):
            for channel, share, lift, scale in zip(channels, [0.50, .27, .23], [.19, .13, .07], [105, 95, 85]):
                count = rng.poisson(local_demand * share * (1 + .02*week) * (1 + lift*treated*(week >= 8)))
                for _ in range(count):
                    gross = round(rng.gamma(5, scale/5), 2)
                    discount = round(gross * rng.uniform(0, .16), 2)
                    refund = round(gross-discount, 2) if rng.random() < .07 else 0
                    cogs = round(gross * (.39 if refund == 0 else .12), 2)
                    variable = round(gross * {"Brand site": .11, "Marketplace": .19, "Retail partner": .14}[channel], 2)
                    orders.append((len(orders)+1, market, week, channel, gross, discount, refund, cogs, variable))
markets = pd.DataFrame(markets, columns="market_id pair_id treated incremental_media_spend".split())
orders = pd.DataFrame(orders, columns="order_id market_id week channel gross discount refund cogs variable_cost".split())
assert orders.order_id.is_unique and markets.groupby("pair_id").treated.sum().eq(1).all()
assert orders.market_id.isin(markets.market_id).all()
assert (orders.refund <= (orders.gross-orders.discount).round(2)).all()
markets.to_csv(out/"markets.csv", index=False)
orders.to_csv(out/"orders.csv", index=False)
with sqlite3.connect(":memory:") as db:
    markets.to_sql("markets", db, index=False)
    orders.to_sql("orders", db, index=False)
    summary = pd.read_sql_query((out/"analysis.sql").read_text(), db)
summary.to_csv(out/"channel_period_metrics.csv", index=False)
boot_rng = np.random.default_rng(240)
results = []
for channel, rows in [*summary.groupby("channel"), ("All channels", summary)]:
    agg = rows.groupby(["pair_id", "treated", "period"])[["net_sales", "contribution"]].sum().unstack(["treated","period"])
    sales = (agg["net_sales"][1,"test"]-agg["net_sales"][1,"pre"])-(agg["net_sales"][0,"test"]-agg["net_sales"][0,"pre"])
    cm = (agg["contribution"][1,"test"]-agg["contribution"][1,"pre"])-(agg["contribution"][0,"test"]-agg["contribution"][0,"pre"])
    positions = boot_rng.integers(0, len(agg), (2500, len(agg)))
    lo, hi = np.quantile(cm.to_numpy()[positions].mean(axis=1), [.025,.975])
    results.append((channel, sales.mean(), cm.mean(), lo, hi))
effects = pd.DataFrame(results, columns=["channel","incremental_net_sales_per_market","incremental_contribution_per_market","ci_low","ci_high"])
effects.to_csv(out/"experiment_effects.csv", index=False)
total = effects.iloc[-1]
assert np.isclose(total.incremental_contribution_per_market, effects.iloc[:-1].incremental_contribution_per_market.sum())
assert np.isclose(summary.net_sales.sum(), (orders.gross-orders.discount-orders.refund).sum())
spend = markets.loc[markets.treated.eq(1),"incremental_media_spend"].mean()
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(effects.channel, effects.incremental_contribution_per_market, color="#286850")
ax.axvline(spend, color="#8d402d", linestyle="--", label="Campaign cost per treated market")
ax.legend(loc="lower right")
ax.set_xlabel("Estimated incremental contribution per market, before media ($)")
ax.set_title("An omnichannel campaign can lift sales and still miss payback")
fig.tight_layout()
fig.savefig(out/"decision_chart.png", dpi=160)
net = total.incremental_contribution_per_market-spend
decision = "Do not expand the campaign at the tested cost" if net < 0 else "Consider a controlled expansion at the tested cost"
(out/"analysis_summary.md").write_text(f"""# Omnichannel campaign measurement

**Fictional scenario using generated data.** {len(markets):,} markets in 40 randomized pairs, {len(orders):,} orders and 16 weeks. Markets were matched on expected demand and one market in each pair was randomized to a campaign. Weeks 0–7 are baseline and weeks 8–15 are test. All markets have ordinary selling activity. The test adds ${spend:,.0f} per treated market.

## Results and decision

**{decision}.** Estimated incremental sales were ${total.incremental_net_sales_per_market:,.0f} per treated market; contribution before campaign costs was ${total.incremental_contribution_per_market:,.0f} (95% paired bootstrap interval ${total.ci_low:,.0f} to ${total.ci_high:,.0f}). Estimated contribution after media was ${net:,.0f}, with a break-even media cost of ${total.incremental_contribution_per_market:,.0f}. The interval reflects variation across simulated market pairs.

The primary decision uses all-channel contribution after media. Channel estimates diagnose where sales appeared and do not identify separate media-channel effects. For a follow-up test, lower campaign cost, prespecify contribution as the primary outcome, and check for geographic spillovers and delayed refunds.

## Method and BI

Use pair-level difference-in-differences in dollar totals, equally weighted across the 40 pairs. The two periods have equal length. Resample pairs for the contribution interval. The SQL aggregates the complete simulated order data by market, channel and period. In a BI view, display net sales, refunds and contribution by channel and period. For the executive view, show the all-channel result and cost hurdle. Campaign spend is at market grain and should never be summed after joining it directly to orders.

## Files and dictionary

- markets.csv, one row per market. pair_id identifies the matched pair. treated marks campaign assignment. incremental_media_spend is dollars over the full test.
- orders.csv, one row per order. market_id joins markets. week is zero-based. channel is the selling channel. gross, discount, refund, cogs and variable_cost are dollars. cogs includes recovery assumptions for returns. Orders have settled refunds already included.
- channel_period_metrics.csv, SQL output at market × channel × period. Net sales equal gross less discounts and refunds. Contribution equals net sales less cost of goods and variable selling costs.
- experiment_effects.csv, per-market point estimates and bootstrap bounds for contribution before media.
- decision_chart.png, summary chart.
- Rebuild with python generate_and_analyze.py after installing requirements.txt. Seed, generation parameters and validation checks are included.
""", encoding="utf-8")
