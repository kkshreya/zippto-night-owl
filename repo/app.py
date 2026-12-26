import base64
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
st.set_page_config(page_title="Zippto Night Owl", page_icon=str(ROOT / "assets/icon.png"), layout="wide")

@st.cache_data
def uri(name):
    mime = "png" if name.endswith("png") else "jpeg"
    return f"data:image/{mime};base64," + base64.b64encode((ROOT / "assets" / name).read_bytes()).decode()

@st.cache_data
def load():
    o = pd.read_parquet(ROOT / "data/orders_clean.parquet")
    o["d"] = pd.to_datetime(o.d)
    sn = pd.read_csv(ROOT / "data/store_nights.csv", parse_dates=["d"])
    o["band"] = pd.cut(o.hr, [-1, 3, 11, 16, 21, 23], labels=["00-04 night", "04-12 morning", "12-17 afternoon", "17-22 evening", "22-24 late"]).astype(str)
    night = o.hr.lt(4) & o.d.ge("2026-09-28")
    n = o[night].groupby(["store_id", "d"]).size()
    o = o.join((sn.set_index(["store_id", "d"]).store_cost / n).rename("store_cost"), on=["store_id", "d"])
    o["store_cost"] = o.store_cost.where(night, 0).fillna(0)
    o["margin"] = o.net_revenue - o.rider_cost - o.packaging - o.store_cost
    o["grp"] = o.grp.fillna("unassigned")
    return o

o = load()
s = st.sidebar
dark = s.toggle("🌙 Night mode", True)
ink, sub, card, line, sky, veil = (("#f6f2ff", "#b9b6dc", "rgba(24,27,70,.82)", "rgba(255,212,110,.22)", "linear-gradient(180deg,#090c28,#171b52 70%,#2c2466)", "rgba(9,12,40,.72)") if dark else
                                   ("#1d1b3a", "#5b5878", "rgba(255,255,255,.9)", "rgba(214,59,47,.18)", "linear-gradient(180deg,#bfe3ff,#fff1d6 70%,#ffe0c2)", "rgba(255,249,238,.84)"))
orb = "box-shadow:-18px 10px 0 0 #ffd873;background:transparent" if dark else "background:#ffc83d;box-shadow:0 0 50px 18px rgba(255,200,61,.5)"
cloud = "rgba(105,96,190,.28)" if dark else "rgba(255,255,255,.9)"
stars = ",".join(f"{(i*137)%100}vw {(i*61)%100}vh 0 0 #fff4c2" for i in range(1, 60)) if dark else "0 0 transparent"

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Baloo+2:wght@600;800&family=Nunito+Sans:wght@400;700&display=swap');
.stApp{{background:{sky};color:{ink};font-family:'Nunito Sans',sans-serif;transition:color .4s}}
header[data-testid=stHeader]{{background:transparent}}
.sky{{position:fixed;inset:0;pointer-events:none;overflow:hidden;z-index:0}}
.stars{{width:2px;height:2px;border-radius:50%;box-shadow:{stars};animation:twinkle 4s ease-in-out infinite alternate}}
.orb{{position:absolute;top:80px;right:7vw;width:60px;height:60px;border-radius:50%;{orb};animation:float 7s ease-in-out infinite alternate}}
.cloud{{position:absolute;left:0;width:220px;height:46px;border-radius:50px;background:{cloud};filter:blur(3px);animation:drift 70s linear infinite}}
@keyframes twinkle{{to{{opacity:.3}}}} @keyframes float{{to{{transform:translateY(14px)}}}}
@keyframes drift{{from{{transform:translateX(-260px)}}to{{transform:translateX(100vw)}}}}
@keyframes rise{{from{{opacity:0;transform:translateY(12px)}}}}
[data-testid=stSidebar]{{background:linear-gradient({veil},{veil}),url({uri('night.jpg')}) center bottom/cover}}
.stApp label,.stApp label p,.stApp h3,[data-testid=stCaptionContainer] p{{color:{ink}!important}}
[data-baseweb=select]>div,[data-baseweb=popover] ul{{background:{card}!important;color:{ink}!important;border-color:{line}!important}}
[data-baseweb=popover] li{{color:{ink}!important;background:{'#181b46' if dark else '#fff'}}}
.hero{{display:flex;align-items:center;gap:20px;padding:28px;border-radius:24px;min-height:230px;color:#fff;
 background:linear-gradient(90deg,#0d1036 35%,rgba(13,16,54,.25) 75%),url({uri('scene.jpg')}) right 62%/auto 165% no-repeat,#0d1036;animation:rise .7s ease-out}}
.hero img{{width:92px;animation:float 3s ease-in-out infinite alternate}}
.hero h1{{font:800 2.6rem/1.1 'Baloo 2',sans-serif;color:#ffd873;margin:0;padding:0}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;margin:8px 0}}
.kpi,.tbl{{background:{card};border:1px solid {line};border-radius:16px}}
.kpi{{padding:14px 16px;transition:transform .25s,background .4s;animation:rise .6s ease-out both}}
.kpi:hover{{transform:translateY(-4px)}} .kpi span{{color:{sub}}}
.kpi b{{display:block;font:800 1.8rem 'Baloo 2',sans-serif;color:{ink}}}
.tbl{{overflow:auto;max-height:380px}} .tbl table{{width:100%;border-collapse:collapse;color:{ink}}}
.tbl th,.tbl td{{padding:8px 12px;text-align:right;border:0;border-bottom:1px solid {line};white-space:nowrap}}
[data-testid=stVegaLiteChart]{{background:{card};border-radius:16px;padding:10px}}
@media(max-width:700px){{.hero{{flex-direction:column;align-items:flex-start}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}
</style>
<div class="sky"><div class="stars"></div><div class="orb"></div><div class="cloud" style="top:22%"></div><div class="cloud" style="top:64%;animation-delay:-35s"></div></div>
<div class="hero"><img src="{uri('icon.png')}" alt="Night Owl icon"><div><h1>Zippto Night Owl</h1>Are late-night orders making or losing money?</div></div>""", unsafe_allow_html=True)

f = {c: s.multiselect(label, sorted(o[c].unique())) for c, label in [("city", "City"), ("band", "Hour band"), ("grp", "Experiment group")]}
lo, hi = s.slider("Week (9 = night launch, 28 Sep)", 1, 16, (9, 16))
refunds = s.checkbox("Deduct refunds from margin")
v = o[o.week.between(lo, hi)]
for c, sel in f.items():
    if sel:
        v = v[v[c].isin(sel)]
if v.empty:
    st.info("No orders match these filters. Remove a filter or widen the weeks.")
    st.stop()
v = v.assign(margin=v.margin - (v.refund if refunds else 0))

def kpis(g):
    return {"Orders": len(g), "GMV ₹": g.gmv.sum(), "AOV ₹": g.gmv.mean(), "Margin/order ₹": g.margin.mean(),
            "Repeat rate %": 100 * g.customer_id.value_counts().ge(2).mean(), "On-time %": 100 * g.on_time.mean()}

def fmt(name, x):
    return f"{x:,.2f}" if "Margin" in name else f"{x:,.1f}" if "%" in name else f"{x:,.0f}"

def show(df):
    st.markdown(f'<div class="tbl">{df.to_html(index=False, border=0)}</div>', unsafe_allow_html=True)

def table(by, label):
    show(pd.DataFrame([{label: key, **{n: fmt(n, x) for n, x in kpis(g).items()}} for key, g in v.groupby(by)]))

k = kpis(v)
st.markdown('<div class="kpis">' + "".join(f'<div class="kpi"><span>{n}</span><b>{fmt(n, x)}</b></div>' for n, x in k.items()) + "</div>", unsafe_allow_html=True)
st.caption("Repeat rate: customers in this selection with 2+ orders. Night margin includes store cost.")

st.subheader("Weekly trend")
a, b = st.columns(2)
metric = a.selectbox("Measure", list(k), index=3)
split = b.selectbox("Split by", ["band", "city", "grp"], format_func={"band": "Hour band", "city": "City", "grp": "Experiment group"}.get)
t = pd.DataFrame([{"Week": w, "Series": key, "Value": kpis(g)[metric]} for (w, key), g in v.groupby(["week", split])])
chart = alt.Chart(t).mark_line(point=alt.OverlayMarkDef(size=70), strokeWidth=3).encode(
    x=alt.X("Week:O", axis=alt.Axis(labelAngle=0)), y=alt.Y("Value:Q", title=metric),
    color=alt.Color("Series:N", title=None, scale=alt.Scale(range=["#f0a500", "#e5483b", "#4c8dff", "#22b59a", "#a374ff"]), legend=alt.Legend(orient="top")),
    tooltip=["Week", "Series", alt.Tooltip("Value:Q", format=",.2f")])
st.altair_chart(chart.properties(height=320, background="transparent").configure_axis(labelColor=ink, titleColor=ink, gridColor=line)
                .configure_legend(labelColor=ink), theme=None, width="stretch")

st.subheader("Drill down from city to store to orders")
table("city", "City")
city = st.selectbox("City to open", sorted(v.city.unique()))
v = v[v.city == city]
table("store_id", "Store")
store = st.selectbox("Store to open", sorted(v.store_id.unique()))
cols = ["order_id", "d", "hr", "grp", "gmv", "discount", "delivery_fee", "refund", "rider_cost", "store_cost", "margin", "on_time"]
rows = v[v.store_id == store][cols].sort_values("margin")
show(rows.head(50).assign(d=lambda x: x.d.dt.date).round(2))
st.download_button("Download this store’s orders", rows.to_csv(index=False), f"{store}.csv", "text/csv")
st.caption("The table shows the 50 lowest-margin orders.")
