import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    o = pd.read_parquet("data/orders_clean.parquet")
    o["d"] = pd.to_datetime(o.d)
    sn = pd.read_csv("data/store_nights.csv", parse_dates=["d"])
    band = pd.cut(o.hr, [-1, 3, 11, 16, 21, 23], labels=["00-04 night", "04-12 morning", "12-17 afternoon", "17-22 evening", "22-24 late"])
    o["band"] = band.astype(str)
    # spread each store-night's cost over that store-night's orders
    night = o.hr.lt(4) & o.d.ge("2026-09-28")
    n = o[night].groupby(["store_id", "d"]).size().rename("n")
    share = (sn.set_index(["store_id", "d"]).store_cost / n).rename("store_cost")
    o = o.join(share, on=["store_id", "d"])
    o["store_cost"] = o.store_cost.where(night, 0).fillna(0)
    o["margin"] = o.net_revenue - o.rider_cost - o.packaging - o.store_cost
    o["grp"] = o.grp.fillna("unassigned")
    return o

o = load()
st.title("Zippto Night Owl")
s = st.sidebar
f = {c: s.multiselect(label, sorted(o[c].unique())) for c, label in
     [("city", "City"), ("band", "Hour band"), ("grp", "Experiment group")]}
lo, hi = s.slider("Week (9 = night launch, 28 Sep)", 1, 16, (9, 16))
refunds = s.checkbox("Deduct refunds from margin", False)
v = o[o.week.between(lo, hi)]
for c, sel in f.items():
    if sel:
        v = v[v[c].isin(sel)]
if v.empty:
    st.info("No orders match these filters.")
    st.stop()
v = v.assign(margin=v.margin - (v.refund if refunds else 0))

def kpis(g):
    return pd.Series({"Orders": len(g), "GMV ₹": g.gmv.sum(), "AOV ₹": g.gmv.mean(), "Margin/order ₹": g.margin.mean(),
                      "Repeat rate %": 100 * g.customer_id.value_counts().ge(2).mean(), "On-time %": 100 * g.on_time.mean()})

def table(by):
    return pd.DataFrame({k: kpis(g) for k, g in v.groupby(by)}).T.round(2)

k = kpis(v)
for col, (name, val) in zip(st.columns(6), k.items()):
    col.metric(name, f"{val:,.2f}" if "Margin" in name else f"{val:,.1f}" if "%" in name else f"{val:,.0f}")
st.caption("Repeat rate = share of customers in the current selection with 2+ orders. Store cost is included in night margin.")

metric = st.selectbox("Weekly trend", list(k.index), index=3)
split = st.radio("Split by", ["band", "city", "grp"], horizontal=True)
st.line_chart(pd.DataFrame({key: {w: kpis(x)[metric] for w, x in g.groupby("week")} for key, g in v.groupby(split)}))

st.subheader("Drill down: city → store → orders")
st.dataframe(table("city"), width="stretch")
city = st.selectbox("City", sorted(v.city.unique()))
v_all, v = v, v[v.city == city]
st.dataframe(table("store_id"), width="stretch")
store = st.selectbox("Store", sorted(v.store_id.unique()))
cols = ["order_id", "d", "hr", "grp", "gmv", "discount", "delivery_fee", "refund", "rider_cost", "store_cost", "margin", "on_time"]
st.dataframe(v[v.store_id == store][cols].sort_values("margin").head(500), hide_index=True, width="stretch")
st.caption("500 lowest-margin orders for the selected store.")
