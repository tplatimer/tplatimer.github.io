"""Build Powell Latimer's portfolio.

    python build.py            writes ./site (deploy this folder to GitHub Pages)
    python build.py --preview  also writes ./preview.html (single file, for review)

Edit page copy in the PAGES section. Chart numbers are read from ./data.
"""
import base64, re, shutil, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
DATA = ROOT / "data"
EMAIL = "powell.latimer@gmail.com"
LINKEDIN = "https://www.linkedin.com/in/powell-latimer/"
GITHUB = "https://github.com/tplatimer/"
SOTBM = "https://www.tbmcouncil.org/discover/research/state-of-tbm/2026-state-of-tbm/"
SALARY = "https://www.tbmcouncil.org/discover/research/salary-and-career-report/"
BLUE, ORANGE, TEAL = "#2f5bea", "#d9660f", "#0b8f7a"
OFFER_COLOR = {"Standard": BLUE, "Deep discount": ORANGE, "Meal credit": TEAL}
OFFERS = ["Standard", "Deep discount", "Meal credit"]

food = pd.read_csv(DATA / "subscription/experiment_metrics.csv").set_index("offer").loc[OFFERS]
calib = pd.read_csv(DATA / "subscription/model_calibration.csv")
effects = pd.read_csv(DATA / "campaign/experiment_effects.csv").set_index("channel")
periods = pd.read_csv(DATA / "campaign/channel_period_metrics.csv")
SPEND = 5000


def money(v, d=0):
    return ("−" if v < 0 else "") + f"${abs(v):,.{d}f}"


# ---------- components ----------
def table(head, rows, caption):
    h = "".join(f'<th scope="col">{c}</th>' for c in head)
    b = "".join("<tr>" + f'<th scope="row">{r[0]}</th>' + "".join(f"<td>{c}</td>" for c in r[1:]) + "</tr>" for r in rows)
    return f'<div class="scroll"><table><caption>{caption}</caption><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def bars(rows, top, fmt, label):
    """rows: (name, value, color)"""
    out = "".join(
        f'<div class="bar-row"><span class="bar-name">{n}</span><span class="track">'
        f'<span class="fill" style="width:{v/top*100:.2f}%;background:{c}" data-tip="{n}: {fmt(v)}" tabindex="0"></span></span>'
        f'<span class="bar-val">{fmt(v)}</span></div>' for n, v, c in rows)
    return f'<div class="bars" role="group" aria-label="{label}">{out}</div>'


def intervals(rows, lo, hi, ref, ref_label, fmt, ticks, label):
    """Point estimate with interval. rows: (name, point, low, high, color)"""
    x = lambda v: (v - lo) / (hi - lo) * 100
    out = ""
    for n, p, a, b, c in rows:
        tip = f"{n}: {fmt(p)} (95% interval {fmt(a)} to {fmt(b)})"
        out += (f'<div class="int-row"><span class="bar-name">{n}</span><span class="plot" data-tip="{tip}" tabindex="0">'
                f'<span class="ref" style="left:{x(ref):.2f}%"></span>'
                f'<span class="whisk" style="left:{x(a):.2f}%;width:{x(b)-x(a):.2f}%;background:{c}"></span>'
                f'<span class="pt" style="left:{x(p):.2f}%;background:{c}"></span></span>'
                f'<span class="bar-val">{fmt(p)}</span></div>')
    axis = "".join(f'<span style="left:{x(t):.2f}%">{fmt(t)}</span>' for t in ticks)
    return (f'<div class="intervals" role="group" aria-label="{label}">{out}<div class="int-row axis"><span></span>'
            f'<span class="plot">{axis}</span><span></span></div><p class="key"><span class="dash"></span>{ref_label}. '
            f'Dots are estimates; lines are 95% intervals.</p></div>')


def figure(title, body, note):
    return f'<figure><h3>{title}</h3>{body}<figcaption>{note}</figcaption></figure>'


def flow(steps, label):
    return f'<ol class="flow" aria-label="{label}">' + "".join(f"<li><strong>{a}</strong><span>{b}</span></li>" for a, b in steps) + "</ol>"


SYN = '<p class="tag synth">Fictional scenario using generated data</p>'
REAL = '<p class="tag real">Past work</p>'


def entry(href, title, blurb, result, tag):
    return f'<li><a class="entry" href="{href}"><span class="entry-main"><strong>{title}</strong><span>{blurb}</span></span><span class="entry-result">{result}</span><span class="entry-kind">{tag}</span></a></li>'


E_DONOR = entry("donor.html", "Next-best donor touchpoint", "A model that put a recommended next step inside gift officers’ CRM.", "About 30% lower donor churn, observed", "Past work")
E_CAP = entry("capacity.html", "Staffing and capacity forecast", "Seeing staffing pressure before committing to the next project.", "Used for resourcing and hiring talks", "Past work")
E_TBM = entry("tbm.html", "AI economics in the State of TBM", "Survey design through cohort analysis and published findings.", "Only 20% can model full AI cost", "Research")
E_SUB = entry("subscription.html", "Which intro offer pays back?", "The offer that wins signups loses on 90-day contribution.", f"Meal credit: {money(food.loc['Meal credit','contribution_per_visitor'],2)} per visitor", "Synthetic demo")
total = effects.loc["All channels"]
net, nlo, nhi = total.incremental_contribution_per_market - SPEND, total.ci_low - SPEND, total.ci_high - SPEND
E_DTC = entry("campaign.html", "Does an omnichannel campaign pay back?", "Sales rose across channels. Contribution did not clearly cover media.", f"{money(net)} per market after media", "Synthetic demo")


def entries(*e):
    return f'<ul class="entries">{"".join(e)}</ul>'


# ---------- hero: 40 simulated market pairs ----------
def hero():
    a = periods.groupby(["pair_id", "treated", "period"]).contribution.sum().unstack(["treated", "period"])
    d = ((a[1, "test"] - a[1, "pre"]) - (a[0, "test"] - a[0, "pre"]) - SPEND).sort_values()
    assert abs(d.mean() - net) < 0.01
    lo = int(d.min() // 2000) * 2000
    hi = int(d.max() // 2000 + 1) * 2000
    step = (hi - lo) / 32
    stack, dots = {}, ""
    for i, (pair, v) in enumerate(d.items()):
        k = int((v - lo) // step)
        n = stack.get(k, 0)
        stack[k] = n + 1
        x = (k + .5) / 32 * 100
        sx, sy = (pair * 37 + 11) % 97 + 1.5, (pair * 53 + 7) % 89
        c = TEAL if v > 0 else ORANGE
        dots += (f'<span class="dot" style="--x:{x:.2f}%;--y:{n};--sx:{sx:.1f}%;--sy:{sy}%;--c:{c}" '
                 f'data-tip="Market pair {pair + 1}: {money(v)} after media"></span>')
    zero = (0 - lo) / (hi - lo) * 100
    wins = int((d > 0).sum())
    return f'''<figure class="hero-plot">
<div class="swarm" id="swarm" role="img" aria-label="Dot plot of contribution after media for 40 simulated market pairs. {wins} came out ahead and {40-wins} behind. The average was {money(net)}.">
<span class="zero" style="left:{zero:.2f}%"><span>break-even</span></span>{dots}</div>
<div class="swarm-axis" aria-hidden="true"><span>{money(lo)}</span><span>{money(hi)}</span></div>
<figcaption><span>40 simulated market pairs from my <a href="campaign.html">campaign payback demo</a>. <b class="up">{wins} came out ahead</b>, <b class="down">{40-wins} behind</b>, after media cost.</span>
<button type="button" id="shuffle" aria-pressed="false">Scramble the data</button></figcaption></figure>'''


# ---------- PAGES ----------
def p_home():
    return f'''<section class="hero"><h1>I like messy data and hard questions.</h1>
<p class="lede">I’m Powell Latimer, a hands-on analytics leader and data scientist. I build models, forecasts and research that help people decide what to do next, ideally with a larger vision in mind: making the world a slightly better place.</p></section>
{hero()}
<section><h2>Selected work</h2>{entries(E_DONOR, E_TBM, E_CAP)}<p><a href="work.html">All past work</a></p></section>
<section><h2>Applied demos</h2><p>Two business decisions, worked end to end on data I generated for the purpose.</p>{entries(E_SUB, E_DTC)}</section>
<section><h2>Published research</h2><p>I’m the sole author of the <a href="{SOTBM}">2026 State of TBM</a> and the <a href="{SALARY}">2026 TBM Salary &amp; Career Report</a>, and owned both from survey design through reporting.</p></section>'''


def p_work():
    return f'''<h1>Past work</h1><p class="lede">Three problems from client delivery, practice leadership and industry research.</p>{entries(E_DONOR, E_CAP, E_TBM)}
<h2>Applied AI</h2><p>At the TBM Council I developed three AI applications: one for repeatable research outputs, one for brainstorming and synthesis, and one for project management workflows.</p>'''


def p_donor():
    q = table(["Fictional donor", "Cohort", "60-day probability", "Recommended touch", "Modeled change"],
              [["Avery Morgan", "Recently lapsed", "28%", "Personal check-in", "+9 pp"],
               ["Jordan Lee", "Engaged first-time donor", "19%", "Impact update", "+5 pp"],
               ["Casey Rivera", "Active recurring donor", "67%", "Personal thank-you", "+2 pp"]],
              "Illustrative reconstruction with fictional records and invented scores. pp means percentage points.")
    return f'''{REAL}<h1>Give relationship managers a practical next step for every donor</h1>
<p class="lede"><strong>Result:</strong> across deployments I observed roughly 30% lower donor churn and 15–25% higher average lifetime value, with variation across clients. Gift officers were able to manage more relationships.</p>
<h2>The decision</h2><p>How should a gift officer spend the next hour? Each client chose what mattered most, such as retention, acquisition or lifetime value, and I built the system to serve those different objectives.</p>
<h2>How it worked</h2>{flow([("Assemble", "SQL to join and clean giving, engagement, wealth and psychographic data"), ("Segment", "5–7 interpretable donor groups, each with its own multi-stage marketing path"), ("Model", "Latent-state models in R estimating the chance of a gift in 45–90 days and the change a touchpoint might make"), ("Act", "An automated integration placing flags and next steps in the CRM")], "Pipeline from data to CRM")}
<h2>What a gift officer saw</h2>{q}
<h2>What I did</h2><p>I built the system, from data preparation in SQL and modeling in R to the automated CRM integration.</p>
<h2>Limits</h2><p>These outcomes are observational. This page does not present a baseline period or comparison design, so they should not be read as proof that the system caused the changes. Predicted changes in the table are model estimates. Client and vendor details are withheld.</p>'''


def p_capacity():
    months = [("Month 1", 82, 8), ("Month 2", 78, 15), ("Month 3", 70, 29), ("Month 4", 55, 38), ("Month 5", 43, 36), ("Month 6", 34, 31)]
    cols = "".join(f'<div class="col"><div class="stack" data-tip="{m}: {a}% committed, {b}% prospective" tabindex="0">'
                   f'<span style="height:{b/1.3:.1f}%;background:#a9bcf7"></span><span style="height:{a/1.3:.1f}%;background:{BLUE}"></span></div><span>{m.replace("Month ", "M")}</span></div>' for m, a, b in months)
    chart = (f'<p class="legend"><span><i style="background:{BLUE}"></i>Committed</span><span><i style="background:#a9bcf7"></i>Prospective</span><span><i class="line"></i>Available hours (100%)</span></p>'
             f'<div class="cols"><span class="cap" style="bottom:calc({100/1.3:.1f}% * .88 + 12%)"></span>{cols}</div>'
             + table(["Month", "Committed", "Prospective", "Total"], [[m, f"{a}%", f"{b}%", f"{a+b}%"] for m, a, b in months], "Share of available hours, illustrative"))
    return f'''{REAL}<h1>See staffing pressure before committing to the next project</h1>
<p class="lede"><strong>Result:</strong> at Modea I built a forecast that was used internally to support resource allocation and hiring discussions.</p>
<h2>The decision</h2><p>When can a team take on new work, and when do projected commitments justify hiring?</p>
<h2>How it worked</h2>{flow([("Gather", "Jira-based project information, expected hours and paid time off"), ("Separate", "Committed work from possible projects"), ("Forecast", "Staffing and utilization against availability"), ("Revisit", "Update assumptions with stakeholders")], "Forecast process")}
{figure("What the view looks like", chart, "Schematic with invented figures. It is not Modea data. In this example, months 3 and 4 are fine on committed work but tight if prospects close.")}
<h2>How to read it</h2><p>If committed work alone exceeds capacity, escalate now. If only prospective work pushes past it, line up options and watch the pipeline. If both fall well short, there is room to take on more.</p>
<h2>Limits</h2><p>Forecast accuracy and margin impact are not reported here, and the original data is not published.</p>'''


def p_tbm():
    a = bars([("Accurately model the full cost of AI", 20, BLUE), ("Attribute AI consumption to solutions and consumers", 16, BLUE), ("Regularly use AI unit economics", 13, BLUE)], 100, lambda v: f"{v}%", "AI economics capabilities")
    b = bars([("Moderate or high Solutions-layer maturity", 35, TEAL), ("Low or no maturity", 3, "#7a8499")], 100, lambda v: f"{v}%", "Share accurately modeling AI costs by maturity")
    src = f'Source: <a href="{SOTBM}">2026 State of TBM</a>, TBM Council in partnership with ISG Research. See the report for definitions and sample.'
    return f'''<p class="tag real">Published research</p><h1>Most organizations can’t yet say what AI costs them</h1>
<p class="lede"><strong>Finding:</strong> only 20% of organizations accurately model the full cost of AI. Those with moderate or high maturity in the TBM Solutions layer are 12 times more likely to do so than those with low or no maturity.</p>
{figure("Few organizations have the AI economics basics", a, src)}
{figure("Maturity separates those that can model AI cost", b, "A descriptive difference between survey cohorts. It does not show that raising maturity causes better cost models. " + src)}
<h2>The question</h2><p>Which patterns in practitioner survey responses are worth putting in front of technology and finance leaders?</p>
<h2>My role</h2><p>I’m the sole author. I owned survey design, collection, analysis and writing, including the clustering and cohort analysis of responses.</p>
{flow([("Design", "Survey instrument"), ("Collect", "Practitioner responses"), ("Compare", "Clusters and cohorts"), ("Publish", "Findings and guidance")], "Research method")}
<h2>Why it matters to a leader</h2><p>Before debating where to scale AI, check whether you can see its full cost and trace consumption to who is using it. Those are the gaps the figures above point to.</p>'''


def p_demos():
    return f'''<h1>Applied demos</h1>{SYN}<p class="lede">Each demo starts with a business question and ends with a decision. The data is generated, so the code can be shared in full and nothing here describes a real company.</p>{entries(E_SUB, E_DTC)}'''


def code_links(slug, files):
    return '<h2>Reproduce it</h2><p>Run the generator to rebuild the data and results.</p><ul class="files">' + "".join(f'<li><a href="downloads/{slug}/{f}">{f}</a></li>' for f in files) + "</ul>"


def p_subscription():
    f = food
    metric = {"signup": ("Signup rate", "signup_rate", 100, 50, lambda v: f"{v:.1f}%"),
              "active": ("Active at 90 days, per visitor", "active_per_visitor", 100, 50, lambda v: f"{v:.1f}%"),
              "contrib": ("90-day contribution per visitor", "contribution_per_visitor", 1, 60, lambda v: f"${v:.2f}")}
    tabs = "".join(f'<button type="button" data-metric="{k}" aria-pressed="{str(k=="contrib").lower()}">{m[0]}</button>' for k, m in metric.items())
    panels = "".join(f'<div data-panel="{k}"{"" if k=="contrib" else " hidden"}>' + bars([(o, round(f.loc[o, col] * mult, 2), OFFER_COLOR[o]) for o in OFFERS], top, fmt, name) + "</div>" for k, (name, col, mult, top, fmt) in metric.items())
    tbl = table(["Offer", "Assigned", "Signup rate", "Active at 90 days per visitor", "Contribution per visitor", "Difference vs. Standard (95% interval)"],
                [[o, f"{f.loc[o,'assigned']:,.0f}", f"{f.loc[o,'signup_rate']:.1%}", f"{f.loc[o,'active_per_visitor']:.1%}", money(f.loc[o,'contribution_per_visitor'], 2),
                  "Baseline" if o == "Standard" else f"{money(f.loc[o,'delta_vs_standard'],2)} ({money(f.loc[o,'ci_low'],2)} to {money(f.loc[o,'ci_high'],2)})"] for o in OFFERS],
                "Intention-to-treat results. Intervals are unadjusted, pairwise normal approximations.")
    mc = f.loc["Meal credit"]
    sens = f'''<div class="sens" data-base="{mc.contribution_per_visitor}" data-rate="{mc.signup_rate}" data-std="{f.loc['Standard','contribution_per_visitor']}" data-deep="{f.loc['Deep discount','contribution_per_visitor']}">
<label for="cost">Change in Meal credit cost per signup: <output id="cost-out">$0</output></label>
<input type="range" id="cost" min="-12" max="40" step="1" value="0">
<p id="sens-result" aria-live="polite">Meal credit: <b>{money(mc.contribution_per_visitor,2)}</b> per visitor, ahead of Standard.</p></div>'''
    breakeven = mc.delta_vs_standard / mc.signup_rate
    cal = ""
    for r in calib.itertuples():
        cal += f"<tr><th scope='row'>{r.risk_quintile}</th><td>{r.count}</td><td>{r.predicted:.1%}</td><td>{r.actual:.1%}</td></tr>"
    calbars = "".join(f'<h4>Group {r.risk_quintile}</h4>' + bars([("Predicted", round(r.predicted * 100, 1), "#7a8499"), ("Actual", round(r.actual * 100, 1), BLUE)], 100, lambda v: f"{v:.1f}%", f"Calibration group {r.risk_quintile}") for r in calib.itertuples())
    return f'''{SYN}<h1>The offer that wins signups isn’t the one that pays back</h1>
<p class="lede"><strong>Decision:</strong> take Meal credit to a confirmatory test. Deep discount led signups at {f.loc['Deep discount','signup_rate']:.1%}, but Meal credit led 90-day contribution at {money(mc.contribution_per_visitor,2)} per visitor.</p>
<h2>The question</h2><p>A meal subscription randomizes 18,000 eligible visitors across three introductory offers: Standard (no discount), Deep discount ($30 off the first order) and Meal credit ($12 off). Which one should it pursue?</p>
{figure("Compare the offers by metric", f'<div class="tabs" role="group" aria-label="Choose a metric">{tabs}</div>{panels}', "Per assigned visitor, including people who never ordered. Contribution is after discounts, refunds and variable fulfillment cost, before fixed overhead and paid acquisition.")}
{tbl}
<h2>What if the credit costs more?</h2><p>This holds behavior fixed and only changes the cost. It is arithmetic, not a prediction of how customers would respond. On average, Meal credit stays ahead of Standard until it costs about {money(breakeven)} more per signup.</p>{sens}
<h2>What to test next</h2><p>Run Meal credit against Standard again with contribution named as the primary outcome in advance. Then use the model below to choose who enters a randomized win-back test.</p>
<details><summary>Second view: can day-14 behavior predict who stays?</summary>
<p>A logistic regression scores signups after day 14 for activity in days 63–89. It trains on early weekly cohorts and is tested on later ones. Holdout AUC is 0.671, which is modest. Brier score is 0.217 against 0.239 for a constant baseline (lower is better).</p>
{figure("Calibration by score group, lowest to highest", calbars, "A useful score still doesn’t show that contacting anyone will change what they do. That needs its own experiment.")}
<div class="scroll"><table><caption>Holdout calibration</caption><thead><tr><th scope="col">Score group</th><th scope="col">Customers</th><th scope="col">Predicted</th><th scope="col">Actual</th></tr></thead><tbody>{cal}</tbody></table></div></details>
<h2>Method and limits</h2><p>Visitors were randomized in the simulation and every cohort has a full 90 days of follow-up. Retention among signups alone is descriptive, because the offer affects who signs up. Ninety-day contribution is not lifetime value.</p>
{code_links("subscription", ["generate_and_analyze.py", "analysis.sql", "requirements.txt", "experiment_metrics.csv", "model_calibration.csv"])}'''


def p_campaign():
    t = intervals([("All channels", total.incremental_contribution_per_market, total.ci_low, total.ci_high, BLUE)], 3000, 6000, SPEND, "Dashed line: $5,000 media cost per treated market", money, [3000, 4000, 5000, 6000], "All-channel contribution before media against cost")
    ch = ["Brand site", "Marketplace", "Retail partner"]
    c = intervals([(n, effects.loc[n].incremental_contribution_per_market, effects.loc[n].ci_low, effects.loc[n].ci_high, BLUE) for n in ch], -500, 4500, 0, "Dashed line: zero effect", money, [0, 1500, 3000, 4500], "Contribution before media by channel")
    tbl = table(["Channel", "Incremental net sales", "Incremental contribution before media", "95% interval"],
                [[n, money(effects.loc[n].incremental_net_sales_per_market), money(effects.loc[n].incremental_contribution_per_market), f"{money(effects.loc[n].ci_low)} to {money(effects.loc[n].ci_high)}"] for n in ch + ["All channels"]],
                "Per treated market over the eight-week test")
    return f'''{SYN}<h1>An omnichannel campaign can lift sales and still miss payback</h1>
<p class="lede"><strong>Decision:</strong> don’t expand at $5,000 per market. Estimated contribution after media is {money(net)} (95% interval {money(nlo)} to {money(nhi)}), so payback has not been shown.</p>
<h2>The question</h2><p>A retailer sells through its own site, a marketplace and a retail partner. Does a campaign pay back across all three?</p>
{figure("Contribution before media falls short of the cost", t, f"Estimated sales rose {money(total.incremental_net_sales_per_market)} per market, yet contribution was {money(total.incremental_contribution_per_market)}. The interval’s upper end reaches just past the cost.")}
{figure("Where the effect showed up", c, "Channel results are diagnostics. They don’t isolate the effect of any one media channel. The retail partner interval includes zero.")}
{tbl}
<h2>Method</h2><p>80 markets in 40 matched pairs, one in each randomly assigned to the campaign; 146,025 orders over 16 weeks. I use pair-level difference-in-differences, equally weighted, and resample pairs for the intervals. Media spend is recorded per market and never summed after joining to orders.</p>
<h2>What to do next</h2><p>The break-even media cost is about {money(total.incremental_contribution_per_market)} per market. Retest at a lower cost, name contribution as the primary outcome in advance, and check for geographic spillover and delayed refunds.</p>
{code_links("campaign", ["generate_and_analyze.py", "analysis.sql", "requirements.txt", "markets.csv", "channel_period_metrics.csv", "experiment_effects.csv"])}'''


def p_research():
    return f'''<h1>Published research</h1><p class="lede">I’m the sole author of both reports and owned them from survey design through collection, analysis and reporting.</p>
<article class="report"><h2><a href="{SOTBM}">2026 State of TBM: The AI Economics Advantage</a></h2><p>Technology economics, AI cost management, TBM maturity and what leading practices do differently. Published by the TBM Council in partnership with ISG Research.</p><p><a href="tbm.html">Read my case study on the AI cost findings</a></p></article>
<article class="report"><h2><a href="{SALARY}">2026 TBM Salary &amp; Career Report</a></h2><p>A benchmark of compensation and career progression across the TBM profession.</p></article>
<p class="small">Full reports are hosted by the TBM Council and may require free membership.</p>'''


def p_about():
    return f'''<h1>About me</h1><p class="lede">Tough problems and messy information appeal to me. I like answering those questions with data, and I like rolling up my sleeves.</p>
<p>I started in journalism, as a staff writer and then a web editor. That led to analytics at Modea, where I moved from associate analyst to analytics manager and grew the practice from one person to six while staying hands-on. Since 2024 I’ve led market research and analytics for the TBM Council at IBM.</p>
<p>I do my best work when there’s a larger vision for where we’re going and how we might, just maybe, make the world a slightly better place.</p>
<h2>What I work with</h2><dl><dt>Languages</dt><dd>R, SQL, Python</dd><dt>Data platforms</dt><dd>Google Cloud Platform, BigQuery, Azure</dd><dt>BI and product analytics</dt><dd>Tableau, Looker, Power BI, Domo, GA4, Amplitude, Heap, Freshpaint</dd><dt>Methods</dt><dd>Forecasting, segmentation, experiments, attribution and marketing mix, cohort analysis, surveys and interviews</dd></dl>
<p><a href="resume.html">Read my resume</a></p>'''


JOBS = [("Market Research & Analytics Manager", "IBM, TBM Council", "June 2024 – present", ["Lead market research; design and run mixed-method studies; publish analysis and practical guidance.", "Sole author of the 2026 State of TBM and the 2026 TBM Salary & Career Report.", "Built cohort and clustering analyses supporting the State of TBM research.", "Developed three AI applications for research outputs, brainstorming and synthesis, and project management workflows."]),
        ("Analytics Manager", "Modea", "June 2020 – June 2024", ["Grew the analytics practice from one to six people.", "Guided analytics strategy across more than 20 client relationships.", "Built and deployed a production next-best-touch system delivering scores and suggested actions inside donor relationship workflows.", "Created an internal staffing and utilization forecast from project commitments, prospects and availability."]),
        ("Associate Analyst, Analyst, Senior Analyst", "Modea", "August 2017 – June 2020", ["Built multi-source attribution and conversion models.", "Maintained data pipelines.", "Supported digital product measurement and experimentation."]),
        ("Web Editor", "Roanoke Times", "May 2016 – April 2017", []),
        ("Staff Writer", "Greensboro News & Record", "September 2014 – April 2016", [])]
EDU = "B.A., Journalism and Mass Communication, University of North Carolina at Chapel Hill, 2010"
CERT = "Certified TBM Executive, August 2026"
SKILLS = "R, SQL, Python, Google Cloud Platform, BigQuery, Azure, Tableau, Looker, Power BI, Domo, GA4, Amplitude, Heap, Freshpaint"


def p_resume():
    jobs = "".join(f'<article class="job"><h3>{t}</h3><p class="where">{w}<span>{d}</span></p>' + ("<ul>" + "".join(f"<li>{b.replace('&','&amp;')}</li>" for b in bl) + "</ul>" if bl else "") + "</article>" for t, w, d, bl in JOBS)
    return f'''<h1>Resume</h1><p class="lede">Hands-on analytics leader and data scientist.</p><p class="pdf"><a class="button" href="Powell_Latimer_Resume.pdf">Download PDF</a></p><h2>Experience</h2>{jobs}<h2>Education and certification</h2><p>{EDU}</p><p>{CERT}</p><h2>Tools</h2><p>{SKILLS}</p>'''


PAGES = {"index": ("Powell Latimer: data science and analytics", p_home), "work": ("Past work", p_work), "donor": ("Next-best donor touchpoint", p_donor), "capacity": ("Capacity forecasting", p_capacity), "tbm": ("AI economics research", p_tbm), "demos": ("Applied demos", p_demos), "subscription": ("Intro offer demo", p_subscription), "campaign": ("Campaign payback demo", p_campaign), "research": ("Published research", p_research), "about": ("About", p_about), "resume": ("Resume", p_resume)}
NAV = [("work", "Work"), ("demos", "Demos"), ("research", "Research"), ("about", "About")]
PARENT = {"donor": "work", "capacity": "work", "tbm": "work", "subscription": "demos", "campaign": "demos", "resume": "about"}


def nav(cur):
    return "".join(f'<a href="{k}.html"{" aria-current=page" if k in (cur, PARENT.get(cur)) else ""}>{v}</a>' for k, v in NAV)


def header(cur):
    return f'<a class="skip" href="#main">Skip to content</a><header><a class="name" href="index.html">Powell Latimer</a><nav aria-label="Main">{nav(cur)}</nav></header>'


FOOTER = f'<footer><p>Say hello: <a href="mailto:{EMAIL}">{EMAIL}</a></p><p class="social"><a href="{LINKEDIN}">LinkedIn</a><a href="{GITHUB}">GitHub</a></p></footer><div id="tip" role="tooltip" hidden></div>'

CSS = """
:root{--ink:#14213d;--mute:#515c75;--line:#dce1ee;--bg:#fff;--wash:#f2f5fc;--blue:#2f5bea;--orange:#d9660f;--teal:#0b8f7a;color-scheme:light}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:400 1.0625rem/1.65 'Public Sans',system-ui,sans-serif}
header,main,footer{max-width:60rem;margin:0 auto;padding-left:1.25rem;padding-right:1.25rem}
header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:.5rem 2rem;padding-top:1.5rem;padding-bottom:1.5rem}
h1,h2,h3,.name{font-family:'Bricolage Grotesque','Public Sans',sans-serif;line-height:1.12;letter-spacing:-.015em}
h1{font-size:clamp(2.1rem,5.5vw,3.5rem);font-weight:750;margin:1.5rem 0 1rem;max-width:20ch;text-wrap:balance}
h2{font-size:1.65rem;margin:3rem 0 .75rem}h3{font-size:1.2rem;margin:0 0 1rem}h4{margin:1rem 0 .25rem;font-size:.95rem}
p,dd{max-width:68ch}a{color:var(--blue);text-underline-offset:.18em}
:focus-visible{outline:3px solid var(--orange);outline-offset:2px}
.skip{position:absolute;left:-999px}.skip:focus{left:1rem;top:.25rem;background:#fff}
.name{font-size:1.3rem;font-weight:750;color:var(--ink);text-decoration:none}
nav{display:flex;gap:1.4rem}nav a{color:var(--ink);text-decoration:none;padding:.2rem 0;border-bottom:3px solid transparent}
nav a:hover,nav a[aria-current]{border-color:var(--blue)}
main{padding-bottom:3rem;min-height:60vh}.lede{font-size:1.25rem;color:var(--mute);line-height:1.55}
.lede strong{color:var(--ink)}.hero h1{font-size:clamp(2.6rem,8vw,5rem);max-width:13ch;margin-top:2rem}
.hero-plot{margin:2rem 0 4rem;background:var(--ink);color:#fff;border-radius:20px;padding:1.25rem}
.swarm{position:relative;height:15rem}
.dot{position:absolute;width:13px;height:13px;margin-left:-6.5px;border-radius:50%;background:var(--c);left:var(--x);top:calc(100% - 15px - var(--y)*17px);transition:left 1.2s cubic-bezier(.6,0,.2,1),top 1.2s cubic-bezier(.6,0,.2,1),background-color 1s;box-shadow:0 0 0 1.5px var(--ink)}
.swarm.messy .dot{left:var(--sx);top:var(--sy);background:#a7b1cc}
.zero{position:absolute;top:0;bottom:0;border-left:2px dashed #fff8;transition:opacity .6s}.zero span{position:absolute;left:.5rem;top:0;font-size:.85rem;white-space:nowrap}
.swarm.messy .zero{opacity:0}.swarm-axis{display:flex;justify-content:space-between;border-top:1px solid #fff5;padding-top:.35rem;font-size:.85rem;color:#c9d1e8}
.hero-plot figcaption{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:1rem;color:#e4e9f6;margin-top:1rem}
.hero-plot figcaption>span{max-width:55ch}.hero-plot a{color:#b9c9ff}.up,.down{white-space:nowrap}.up::before,.down::before{content:"";display:inline-block;width:.7em;height:.7em;border-radius:50%;margin-right:.35em;background:var(--teal)}.down::before{background:var(--orange)}
button,.button{font:inherit;font-size:.95rem;cursor:pointer;border:1.5px solid var(--ink);background:#fff;color:var(--ink);border-radius:999px;padding:.4rem 1rem;text-decoration:none;display:inline-block}
.hero-plot button{border-color:#fff}
.entries{list-style:none;padding:0;margin:1.25rem 0;border-top:2px solid var(--ink)}
.entry{display:grid;grid-template-columns:1fr 15rem 7rem;gap:1.25rem;align-items:center;padding:1.2rem .5rem;border-bottom:1px solid var(--line);color:var(--ink);text-decoration:none}
.entry:hover{background:var(--wash)}.entry-main strong{display:block;font:700 1.3rem/1.2 'Bricolage Grotesque',sans-serif;color:var(--blue)}
.entry-main span{color:var(--mute)}.entry-result{font-weight:600;line-height:1.4}.entry-kind{font-size:.85rem;color:var(--mute);text-align:right}
.tag{display:inline-block;margin:1rem 0 0;font-size:.9rem;font-weight:600;border-radius:6px;padding:.15rem .6rem;background:var(--wash)}.synth{background:#fdeedd}
figure{margin:2.5rem 0;padding:1.5rem;background:var(--wash);border-radius:14px}.hero-plot{background:var(--ink)}
figcaption{font-size:.92rem;color:var(--mute);margin-top:1rem}
.bar-row,.int-row{display:grid;grid-template-columns:11rem 1fr 4.5rem;gap:.8rem;align-items:center;margin:.65rem 0}
.bar-name{font-size:.92rem;line-height:1.3}.bar-val{font-weight:700;text-align:right;font-variant-numeric:tabular-nums}
.track{height:1.5rem;border-left:1.5px solid var(--ink)}.fill{display:block;height:100%;border-radius:0 4px 4px 0;min-width:3px}
.plot{position:relative;height:2.4rem;display:block}.ref{position:absolute;top:-.35rem;bottom:-.35rem;border-left:2px dashed var(--ink)}
.whisk{position:absolute;top:calc(50% - 2px);height:4px;border-radius:2px}.pt{position:absolute;top:calc(50% - 7px);width:14px;height:14px;margin-left:-7px;border-radius:50%;box-shadow:0 0 0 2px var(--wash)}
.axis .plot{height:1.4rem;border-top:1px solid #9aa4bd}.axis .plot span{position:absolute;top:.2rem;transform:translateX(-50%);font-size:.78rem;color:var(--mute)}.axis .plot span:first-child{transform:none}.axis .plot span:last-child{transform:translateX(-100%)}
.key{font-size:.85rem;margin:.75rem 0 0}.dash{display:inline-block;height:1em;border-left:2px dashed var(--ink);margin-right:.5rem;vertical-align:middle}
.tabs{display:flex;flex-wrap:wrap;gap:.5rem;margin-bottom:1rem}.tabs button[aria-pressed=true]{background:var(--ink);color:#fff}
.scroll{overflow-x:auto;margin:1.5rem 0}table{border-collapse:collapse;width:100%;font-size:.92rem;font-variant-numeric:tabular-nums}
caption{text-align:left;color:var(--mute);padding-bottom:.5rem;font-size:.88rem}th,td{text-align:left;padding:.55rem .75rem .55rem 0;border-bottom:1px solid var(--line);vertical-align:top}thead th{border-bottom:2px solid var(--ink)}
.flow{list-style:none;padding:0;display:grid;grid-template-columns:repeat(4,1fr);gap:1.25rem;counter-reset:s}.flow li{border-top:4px solid var(--blue);padding-top:.6rem;counter-increment:s}
.flow strong{display:block}.flow strong::before{content:counter(s) ". "}.flow span{font-size:.93rem;color:var(--mute);line-height:1.45;display:block}
.sens{background:var(--wash);border-radius:14px;padding:1.5rem}.sens input{width:100%;accent-color:var(--teal);margin:1rem 0 0}output{font-weight:700}
details{margin:3rem 0;border-block:2px solid var(--ink);padding:1rem 0}summary{cursor:pointer;font-weight:700}
.legend{display:flex;flex-wrap:wrap;gap:1.25rem;font-size:.88rem}.legend i{display:inline-block;width:.85rem;height:.85rem;margin-right:.4rem;vertical-align:-1px}.legend i.line{height:0;border-top:2px dashed var(--ink);vertical-align:4px}
.cols{display:flex;gap:6%;height:17rem;position:relative;padding:0 2%}.col{flex:1;display:flex;flex-direction:column;align-items:center;font-size:.82rem}
.stack{flex:1;width:100%;max-width:4rem;display:flex;flex-direction:column;justify-content:flex-end;gap:2px;border-bottom:1.5px solid var(--ink)}.stack span{display:block}.stack span:first-child{border-radius:4px 4px 0 0}
.cap{position:absolute;left:0;right:0;border-top:2px dashed var(--ink);bottom:calc(1.4rem + (100% - 1.4rem)*.769)!important}
.report{border-top:2px solid var(--ink);padding-bottom:1rem}.report h2{margin-top:1rem}.small{font-size:.9rem;color:var(--mute)}
dl{display:grid;grid-template-columns:13rem 1fr;gap:.5rem 1rem}dt{font-weight:700}dd{margin:0}
.job{border-top:1px solid var(--line);padding:1.25rem 0}.job h3{margin:0}.where{display:flex;flex-wrap:wrap;justify-content:space-between;gap:1rem;margin:.25rem 0;color:var(--mute);max-width:none}
.files{columns:2;padding-left:1.1rem}
footer{border-top:2px solid var(--ink);padding-top:1.5rem;padding-bottom:3rem;display:flex;flex-wrap:wrap;justify-content:space-between;gap:1rem}footer p{margin:0}.social{display:flex;gap:1.25rem}
#tip{position:fixed;z-index:9;pointer-events:none;background:var(--ink);color:#fff;font-size:.85rem;padding:.4rem .65rem;border-radius:6px;max-width:16rem;border:1px solid #fff6}
@media(max-width:44rem){.entry{grid-template-columns:1fr;gap:.4rem}.entry-kind{text-align:left}.bar-row,.int-row{grid-template-columns:1fr 4.5rem;gap:.2rem .6rem}.bar-name{grid-column:1/-1}.int-row.axis>span:first-child{display:none}.flow{grid-template-columns:1fr}dl{grid-template-columns:1fr;gap:0}dd{margin-bottom:.8rem}.files{columns:1}.swarm{height:12rem}.dot{width:8px;height:8px;margin-left:-4px;top:calc(100% - 10px - var(--y)*11px)}figure{padding:1rem}}
@media(prefers-reduced-motion:reduce){.dot,.zero{transition:none}}
@media print{header nav,footer,.pdf,.skip{display:none}}
"""

JS = """
(function(){
var calm=matchMedia('(prefers-reduced-motion: reduce)').matches,s=document.getElementById('swarm'),b=document.getElementById('shuffle');
function set(m){s.classList.toggle('messy',m);b.setAttribute('aria-pressed',m);b.textContent=m?'Sort it out':'Scramble the data'}
if(s){if(!calm){s.classList.add('messy');set(true);setTimeout(function(){set(false)},900)}b.addEventListener('click',function(){set(!s.classList.contains('messy'))})}
document.querySelectorAll('[data-metric]').forEach(function(t){t.addEventListener('click',function(){var f=t.closest('figure');f.querySelectorAll('[data-metric]').forEach(function(o){o.setAttribute('aria-pressed',o===t)});f.querySelectorAll('[data-panel]').forEach(function(p){p.hidden=p.dataset.panel!==t.dataset.metric})})});
var r=document.getElementById('cost');
if(r){r.addEventListener('input',function(){var d=r.closest('.sens').dataset,c=+r.value,v=+d.base-c*+d.rate;
document.getElementById('cost-out').textContent=(c>0?'+$':c<0?'−$':'$')+Math.abs(c);
var w=v>+d.std&&v>+d.deep?'ahead of Standard and Deep discount':v>+d.deep?'behind Standard, ahead of Deep discount':'behind both other offers';
document.getElementById('sens-result').innerHTML='Meal credit: <b>$'+v.toFixed(2)+'</b> per visitor, '+w+'. Standard is $'+(+d.std).toFixed(2)+'; Deep discount is $'+(+d.deep).toFixed(2)+'.'});r.dispatchEvent(new Event('input'))}
var tip=document.getElementById('tip');
function show(e){var t=e.target.closest&&e.target.closest('[data-tip]');if(!t){tip.hidden=true;return}tip.textContent=t.dataset.tip;tip.hidden=false;var q=t.getBoundingClientRect(),x=e.clientX||q.left+q.width/2,y=e.clientY||q.top;tip.style.left=Math.max(8,Math.min(x+12,innerWidth-tip.offsetWidth-8))+'px';tip.style.top=Math.max(8,y-tip.offsetHeight-10)+'px'}
document.addEventListener('pointermove',show);document.addEventListener('focusin',show);addEventListener('scroll',function(){tip.hidden=true})
})();
"""


def fontface(src):
    return "".join(f"@font-face{{font-family:'{n}';src:url({src(f)}) format('woff2');font-weight:100 900;font-display:swap}}" for n, f in [("Bricolage Grotesque", "bricolage-grotesque-latin-wght-normal.woff2"), ("Public Sans", "public-sans-latin-wght-normal.woff2")])


def build():
    SITE.mkdir(exist_ok=True)
    (SITE / "assets").mkdir(exist_ok=True)
    for f in (ROOT / "fonts").glob("*.woff2"):
        shutil.copy(f, SITE / "assets" / f.name)
    (SITE / "assets/style.css").write_text(fontface(lambda f: f) + CSS, encoding="utf-8")
    (SITE / "assets/site.js").write_text(JS, encoding="utf-8")
    shutil.copytree(DATA, SITE / "downloads", dirs_exist_ok=True)
    (SITE / ".nojekyll").write_text("")
    for key, (title, fn) in PAGES.items():
        full = title if key == "index" else f"{title} | Powell Latimer"
        (SITE / f"{key}.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{full}</title><meta name="description" content="Powell Latimer: data science and analytics work, applied demos and published research."><link rel="stylesheet" href="assets/style.css"></head><body>{header(key)}<main id="main">{fn()}</main>{FOOTER}<script src="assets/site.js"></script></body></html>', encoding="utf-8")
    resume_pdf()
    if "--preview" in sys.argv:
        preview()


def preview():
    views = "".join(f'<div class="view" id="v-{k}" hidden>{fn()}</div>' for k, (_, fn) in PAGES.items())
    html = header("index") + f'<main id="main">{views}</main>' + FOOTER
    html = re.sub(r'<p class="pdf">.*?</p>', "", html)
    html = re.sub(r'<h2>Reproduce it</h2>.*?</ul>', '<h2>Reproduce it</h2><p>The generator, SQL and result files are in the downloadable site package.</p>', html, flags=re.S)
    html = re.sub(r'href="(\w+)\.html"', r'href="#\1"', html).replace('href="#main"', 'href="#" data-skip')
    font = lambda f: "data:font/woff2;base64," + base64.b64encode((ROOT / "fonts" / f).read_bytes()).decode()
    router = "var P=" + str(PARENT) + """;function route(){var h=location.hash.slice(1)||'index';if(!document.getElementById('v-'+h))h='index';document.querySelectorAll('.view').forEach(function(v){v.hidden=v.id!=='v-'+h});document.querySelectorAll('nav a').forEach(function(a){var k=a.getAttribute('href').slice(1);k===h||k===P[h]?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current')});scrollTo(0,0)}
addEventListener('hashchange',route);document.addEventListener('click',function(e){var a=e.target.closest('a[href^="#"]');if(!a)return;e.preventDefault();if(a.hasAttribute('data-skip'))return;var h=a.getAttribute('href');try{history.pushState(null,'',h)}catch(x){location.hash=h}route()});addEventListener('popstate',route);route();"""
    (ROOT / "preview.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Powell Latimer Portfolio</title><style>{fontface(font)}{CSS}</style></head><body>{html}<script>{router}{JS}</script></body></html>', encoding="utf-8")


def resume_pdf():
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.colors import HexColor
    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["Normal"], fontName="Helvetica", fontSize=10, leading=13.5)
    h1 = ParagraphStyle("h1", parent=body, fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=HexColor("#14213d"))
    h2 = ParagraphStyle("h2", parent=h1, fontSize=12.5, leading=16, spaceBefore=12, spaceAfter=3, textColor=HexColor("#2f5bea"))
    h3 = ParagraphStyle("h3", parent=body, fontName="Helvetica-Bold", spaceBefore=6)
    bl = ParagraphStyle("li", parent=body, leftIndent=12, bulletIndent=2)
    esc = lambda s: s.replace("&", "&amp;")
    s = [Paragraph("Powell Latimer", h1), Paragraph(f'<a href="mailto:{EMAIL}">{EMAIL}</a>  |  <a href="{LINKEDIN}">linkedin.com/in/powell-latimer</a>  |  <a href="{GITHUB}">github.com/tplatimer</a>', body), Spacer(1, 6), Paragraph("Hands-on analytics leader and data scientist.", body), Paragraph("Experience", h2)]
    for t, w, d, items in JOBS:
        s.append(Paragraph(esc(f"{t}, {w}"), h3))
        s.append(Paragraph(d, body))
        s += [Paragraph(esc(i), bl, bulletText="•") for i in items]
    s += [Paragraph("Education and certification", h2), Paragraph(EDU, body), Paragraph(CERT, body), Paragraph("Tools", h2), Paragraph(SKILLS, body)]
    SimpleDocTemplate(str(SITE / "Powell_Latimer_Resume.pdf"), pagesize=letter, leftMargin=54, rightMargin=54, topMargin=50, bottomMargin=50, title="Powell Latimer Resume", author="Powell Latimer").build(s)


if __name__ == "__main__":
    build()
