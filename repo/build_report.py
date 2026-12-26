import sys, re, pathlib
sys.path.insert(0, "analysis"); import experiment as x
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
for n, f in [("S", "DejaVuSans"), ("SB", "DejaVuSans-Bold"), ("M", "DejaVuSansMono")]:
    pdfmetrics.registerFont(TTFont(n, f"/usr/share/fonts/truetype/dejavu/{f}.ttf"))
pdfmetrics.registerFontFamily("S", normal="S", bold="SB", italic="S", boldItalic="SB")
st = getSampleStyleSheet()
for s in st.byName.values(): s.fontName = "S"
for k in ("Title", "Heading1", "Heading2"): st[k].fontName = "SB"
B = st["BodyText"]; B.fontSize, B.leading = 9, 12.5
small = B.clone("small", fontSize=7.5, leading=9.5); code = B.clone("code", fontName="M", fontSize=5.6, leading=7)
P = lambda t, s=B: Paragraph(t, s); H = lambda t: Paragraph(t, st["Heading2"])
def T(rows, w=None):
    t = Table([[c if not isinstance(c, str) else P(c, small) for c in r] for r in rows], colWidths=w, repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0,0), (-1,-1), .4, colors.lightgrey), ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#e8e8f4")), ("VALIGN", (0,0), (-1,-1), "TOP")]))
    return t
bl = lambda items: [P("• " + i) for i in items]
def doc(path, story, m=40): SimpleDocTemplate(path, pagesize=A4, leftMargin=m, rightMargin=m, topMargin=m, bottomMargin=m).build(story)

fig, ax = plt.subplots(figsize=(7, 2.6)); w = x.wk
ax.errorbar(w.week, w.lift_pct, yerr=[w.lift_pct-w.lo, w.hi-w.lift_pct], marker="o", capsize=3); ax.axhline(0, c="grey", lw=.8)
ax.set_xlabel("week (9 = launch)"); ax.set_ylabel("lift %"); ax.set_title("Free delivery: lift in night orders per assigned user (95% CI)")
fig.tight_layout(); fig.savefig("docs/novelty.png", dpi=180)

# ---- answer table
qs = dict(re.findall(r"-- (Q\d+)\n(.*?);", pathlib.Path("sql/02_questions.sql").read_text(), re.S))
ans = ["<b>316,981</b> delivered orders", "Bengaluru <b>₹3,21,23,772</b> &gt; Mumbai <b>₹2,91,64,027</b> &gt; Gurugram <b>₹1,70,17,373</b> &gt; Hyderabad <b>₹1,68,15,853</b>",
 "<b>16.89%</b> (29,343 of 173,726)", "Night <b>₹475.08</b>; day <b>₹575.30</b>", "Night <b>80.31%</b>; day <b>66.58%</b>",
 "Night <b>−₹21.52</b>; day <b>₹97.17</b> (after refunds: −₹34.44; ₹86.76)", "<b>Hyderabad</b>, −₹52.14 per night order",
 "<b>85.72%</b> (7,687 of 8,968)", "Night <b>2.72%</b>; day <b>1.81%</b>", "<b>3,702</b> (3,579 order rows + 123 refund rows)", "<b>102,224</b>",
 "Free <b>0.7467</b>; control <b>0.6501</b>; lift <b>+14.85%</b>"]
names = ["Delivered orders", "Net GMV by city", "Night share", "AOV", "On-time %", "Contribution margin / order", "Worst city (night)", "Night repeat rate", "Refund rate", "Duplicates removed", "Raw UTC rows", "Experiment night orders / user"]
atable = [["Question", "Answer", "Query (runs on the tables built by sql/01_clean.sql)"]] + [
    [f"{i+1}. {names[i]}", ans[i], Preformatted(qs[f"Q{i+1}"].strip(), code, maxLineLength=68, newLineChars="")] for i in range(12)]

dq = [["Issue", "Rows affected", "Fix"],
 ["Duplicate order_id rows (same order re-recorded, often by both source systems with UTC vs IST stamps)", "3,702 (3,579 order, 123 refund)", "Keep one row per order_id, preferring the app copy. Copies agree on time (in IST), amounts, status and customer."],
 ["City spelled 13 ways (BLR, Bombay, Gurgaon, Hyd, case, trailing space)", "102,359 raw rows not canonical", "Trim, lower-case, map to 4 cities. Checked against each store’s city: no mismatches."],
 ["legacy_pos stamps in UTC (…Z), app in IST", "102,224 raw rows", "Add 5h30m to Z rows before any date or hour logic."],
 ["Refunds are separate negative rows (order_id + -R)", "10,128 raw; 10,005 after dedup and test removal", "Join to the parent order; never count as orders."],
 ["Refund rows are stamped 6 hours after their order", "4,303 would land in the wrong night/day bucket", "Assign every refund to the parent order’s time."],
 ["Test orders (customer C_TEST_QA, ₹1 GMV)", "917 raw; 900 after dedup", "Exclude."],
 ["Cancelled orders", "8,661 after dedup and test removal", "Exclude from delivered metrics."]]
flow = [["Step", "Rows"], ["Raw", "340,249"], ["After dedup", "336,547"], ["After removing test orders", "335,647"],
        ["Delivered orders / refund rows / cancelled", "316,981 / 10,005 / 8,661"]]

fmt = lambda v: f"{v:,.2f}"
ue = [["Hour band", "Orders", "GMV", "Disc.", "Net rev.", "Rider", "Pack.", "Store", "CM", "Refund"]] + [
    [b, f"{r.orders:,.0f}"] + [fmt(r[c]) for c in ["gmv","discount","net_revenue","rider","packaging","store","cm","refund"]] for b, r in x.ue_band.iterrows()]
cm_grid = x.ue_city.cm.unstack()
grid = [["CM/order ₹"] + list(cm_grid.columns)] + [[b] + [fmt(v) for v in r] for b, r in cm_grid.iterrows()]
labels = {"conv": "Conversion (≥1 night order)", "night_orders": "Night orders / user", "day_orders": "Day orders / user", "all_orders": "All orders / user",
          "cm": "Margin / user ₹ (before store cost)", "cm_r": "Same, after refunds ₹", "night_aov": "Night AOV ₹", "all_aov": "All-order AOV ₹", "night_cm_per_order_pre_store": "Night margin / order ₹ (before store)"}
ef = [["Metric (since launch)", "Control", "Free", "Difference [95% CI]", "p"]] + [
    [labels[r.metric], f"{r.control:.3f}", f"{r.free:.3f}", f"{r['diff']:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}]", "&lt;0.001" if r.p < .001 else f"{r.p:.3f}"] for _, r in x.eff.iterrows()]
sc = x.sc.groupby("demand_kept")[["total","total_after_refunds"]].sum()
lakh = lambda v: f"{'−' if v<0 else '+'}₹{abs(v)/1e5:.2f} lakh"
scen = [["8 weeks: all pay ₹25; Hyderabad and Gurugram at 2 night stores", "Before refunds", "After refunds"],
        ["Actual (16 stores, half waived)", "−₹6.32 lakh", "−₹10.11 lakh"]] + [
        [f"Plan, {int(k*100)}% of demand kept in consolidated cities", lakh(r.total), lakh(r.total_after_refunds)] for k, r in sc.iloc[::-1].iterrows()]

story = [P("Zippto Night Owl: are late-night orders making or losing money?", st["Title"]),
 H("Answer"), P("<b>Losing.</b> A night order loses ₹21.52 against a ₹97.17 profit on a day order. It earns ₹48.71 before store cost, but carries ₹70.23 of night store cost. End the fee waiver, cut thin-city night stores, and keep nights only where they clear break-even."),
 P("Definitions: night = 00:00–04:00 IST; since launch = 28 Sep 2026 onwards (8 weeks). Net revenue = 22% × (GMV − discount) + delivery fee. Contribution margin (CM) = net revenue − rider − packaging − night store cost (₹2,300 × 16 stores × 56 nights). Refunds are shown separately because the cost sheet’s formula omits them."),
 H("M1. Data quality"), T(dq, [210, 100, 205]), Spacer(1, 8), T(flow, [220, 180]),
 H("M2. Unit economics (₹ per order, since launch)"), T(ue, [88,44]+[47]*8), Spacer(1, 8), T(grid), Spacer(1, 6),
 P(f"No band but night carries store cost, and no city is night-positive. Break-even needs {x.breakeven['needed']:.0f} night orders per store-night ({x.breakeven['needed_after_refunds']:.0f} after refunds); the actual figure is {x.breakeven['now']:.1f}. Every store-night had at least one order, so no store cost is stranded."),
 PageBreak(), H("M3. The 12 questions"), T(atable, [85, 120, 310]),
 PageBreak(), H("M4. Experiment: free delivery versus control"),
 P(f"<b>Randomisation.</b> {x.n['free_delivery']:,} free vs {x.n['control']:,} control (sample-ratio p={x.srm:.2f}). City mix p={x.city_p:.2f}; pre-launch orders/user p={x.bal.p[0]:.2f}; pre-launch GMV/user p={x.bal.p[1]:.2f}. <b>Signup date is imbalanced</b> (p={x.signup_p:.3f}): free users signed up about {x.signup['free_delivery']-x.signup['control']:.0f} days later on average. Adjusting for signup date, pre-period behaviour and city leaves the results essentially unchanged (night orders {x.adj['diff'][1]:+.3f}, margin ₹{x.adj['diff'][3]:+.2f}). Fees in the data match assignment: ₹0 for free and ₹25 for control at night, ₹15 for both by day."),
 T(ef, [170, 55, 55, 165, 40]), Spacer(1, 6),
 P("Per-user metrics include every assigned user, zeros included (Welch intervals). Per-order metrics use user-clustered standard errors. Several metrics are tested without a multiplicity correction; the night-order effect survives one, the margin-per-user effect (p=0.02) is weaker. Fixed store cost is left out of per-user margin because both groups share the stores."),
 Image("docs/novelty.png", width=500, height=186),
 P(f"<b>Novelty effect: yes.</b> Lift falls from +{x.wk.lift_pct.iloc[0]:.0f}% in week 9 to about zero in week 16 (slope {x.trend.slope:.1f} points/week, p={x.trend.pvalue:.3f}). The 8-week average of +14.85% overstates what the waiver will do from here. The waiver also shows no measurable lift in conversion, AOV or day orders."),
 P("<b>How this could be wrong.</b> Eight weeks may not capture seasonality; the weekly trend rests on only eight points; both groups share riders and stores, so one group’s demand can affect the other’s delivery times; users could share accounts or learn of the other group’s price; and no group was denied night delivery, so the experiment says nothing about whether night itself builds a habit."),
 H("Scenario for the recommendation"), T(scen, [280, 110, 110]),
 P("This is a model, not a measurement. It applies control-group behaviour to all users, holds rider cost and on-time performance fixed, and assumes the stated share of demand moves to the remaining stores. It should be tested before rollout."),
 H("M5. Dashboard"), P("Streamlit app (app.py): orders, GMV, AOV, margin per order, repeat rate and on-time %, filtered by city, hour band, week and experiment group, with city → store → order drill-down. Store cost is spread over each store-night’s orders, so the unfiltered totals match the SQL."),
 H("M7. AI judgment"), P("<b>Where AI helped.</b> Claude (Anthropic) profiled the data, wrote the SQL, statistics and dashboard, and drafted this report and the memo."),
 P("<b>How it was checked.</b> Headline numbers (delivered orders, night share, night CM, UTC rows) were rebuilt in separate pandas code and matched (analysis/crosscheck.py). The dashboard’s night figures were compared with the SQL answers. Cleaned city names were checked against the store table, and charged fees against experiment assignment. These checks were run by the AI; they do not replace review by the author."),
 P("<b>Where it was wrong.</b> A first tabulation showed about 1,500 “night orders” before night delivery had launched, including at stores not enabled for night. They were refund rows, stamped 6 hours after their daytime or evening order, counted as orders. A first attempt to link refunds to orders also matched nothing, because it did not strip the “-R” suffix. Both were fixed; refunds are now joined to the parent and inherit its time."),
 H("Bonus 1. Do night users order more in the day?"),
 P("No sign of it. Day orders per user per week, before → after launch: night users " + f"{x.did.pre_w[True]:.3f} → {x.did.post_w[True]:.3f}; others {x.did.pre_w[False]:.3f} → {x.did.post_w[False]:.3f}. Night users are self-selected, so this is descriptive. The randomised comparison agrees: free delivery did not move day orders. It also suggests night orders are not taking orders away from the day."),
 H("Bonus 2. Four-week night demand forecast"),
 T([["Week starting", "Night orders"]] + [[str(r.week_start), f"{r.night_orders:,}"] for r in x.fcw.itertuples()], [150, 100]),
 P(f"Method: last 14 days’ mean × day-of-week factors from the last 28 days, no trend. Holdout on the final 14 days: {x.mape:.1f}% mean absolute percentage error. It assumes current pricing and stores, and ignores holidays; daily values are in data/forecast.csv.")]
doc("docs/report.pdf", story)

memo = [P("To: CFO · Zippto Night Owl · based on 28 Sep – 22 Nov 2026", small), P("Keep nights on a short leash. End free delivery now.", st["Heading1"]),
 P("<b>Decision.</b> (1) Stop the night fee waiver; charge ₹25 to all. (2) Run a 6-week test with 2 night stores instead of 4 in Hyderabad and Gurugram. (3) At week 6, close nights in any city still below zero margin per order, counting refunds. Do not expand nights."),
 H("Evidence"),
 P("<b>1. Nights lose money today.</b> −₹21.52 per order (day: +₹97.17), about ₹6.3 lakh over 8 weeks, ₹10.1 lakh counting refunds. All four cities are negative: Hyderabad −₹52, Gurugram −₹51, Mumbai −₹9, Bengaluru −₹2."),
 P("<b>2. The problem is store density.</b> A night order makes ₹49 before store cost and carries ₹70 of it. Stores average 33 orders a night; break-even is 47 at today’s mix, lower (about 37) if everyone pays the fee."),
 P("<b>3. Free delivery bought a temporary bump.</b> Night orders per user rose 14.9% on average, but the lift fell from +37% in week 9 to zero in week 16. It cost ₹25 of margin per night order and ₹7 per assigned user overall (95% CI ₹1 to ₹14)."),
 H("What Growth gets right"), P("86% of night customers ordered at night again, and there is no sign night orders take from day orders. But night users do not order more by day, and the waiver built no lasting extra habit."),
 H("Expected effect of the plan (modelled, 8 weeks)"), T(scen, [280, 110, 110]),
 H("Risks"), *bl([
   "After refunds the plan still loses money: it narrows the loss by roughly 70–80%. Night refunds (2.7% of GMV vs 1.8% by day) need their own fix.",
   "Fewer stores means longer rides: demand, rider cost and on-time % (80% at night now) may worsen. Stop the test if on-time falls below the day level (67%) or demand kept drops under 80%.",
   "The experiment covers 8 weeks and compares fee with no fee, not night with no night. Long-term retention value is not measured.",
   "Margins depend on the cost sheet: 22% goods margin and ₹2,300 per store-night."])]
doc("docs/cfo_memo.pdf", memo, 48)
