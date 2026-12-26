"""Experiment readout + unit economics + bonus. Run from repo root after run.py's SQL."""
import duckdb, pathlib, numpy as np, pandas as pd
from scipy import stats
con = duckdb.connect(); con.execute(pathlib.Path("sql/01_clean.sql").read_text())
o = con.execute("select * from orders").df()
a = con.execute("select a.customer_id, experiment_group grp, c.city, signup_date from assign a join customers c using(customer_id)").df()
o["cm"] = o.net_revenue - o.rider_cost - o.packaging          # before store cost
o["cm_r"] = o.cm - o.refund                                   # ... and after refunds
pre, post = o[~o.since_launch], o[o.since_launch]
night, day = post[post.is_night], post[~post.is_night]
def per_user(df, col=None):
    g = df.groupby("customer_id"); return g.size() if col is None else g[col].sum()
U = a.set_index("customer_id")
for name, s in {"pre_orders": per_user(pre), "pre_gmv": per_user(pre, "gmv"), "conv": (per_user(night) > 0).astype(int),
    "night_orders": per_user(night), "day_orders": per_user(day), "all_orders": per_user(post),
    "cm": per_user(post, "cm"), "cm_r": per_user(post, "cm_r"), "night_cm": per_user(night, "cm"), "night_gmv": per_user(night, "gmv")}.items():
    U[name] = s.reindex(U.index).fillna(0)
C, T = U[U.grp == "control"], U[U.grp == "free_delivery"]

def diff(col):
    x, y = C[col].astype(float), T[col].astype(float)
    d = y.mean() - x.mean(); se = np.sqrt(x.var()/len(x) + y.var()/len(y))
    return dict(metric=col, control=x.mean(), free=y.mean(), diff=d, lo=d-1.96*se, hi=d+1.96*se,
                lift_pct=100*d/x.mean(), p=stats.ttest_ind(y, x, equal_var=False).pvalue)

def ratio(df, col, label):
    """per-order mean, delta-method SE clustered on user"""
    out = {}
    for g in ["control", "free_delivery"]:
        u = df[df.grp == g].groupby("customer_id")[col].agg(["sum", "count"])
        r = u["sum"].sum()/u["count"].sum(); e = u["sum"] - r*u["count"]
        out[g] = (r, e.var()/len(u)/u["count"].mean()**2)
    d = out["free_delivery"][0]-out["control"][0]; se = np.sqrt(sum(v for _, v in out.values()))
    return dict(metric=label, control=out["control"][0], free=out["free_delivery"][0], diff=d, lo=d-1.96*se, hi=d+1.96*se,
                lift_pct=100*d/abs(out["control"][0]), p=2*stats.norm.sf(abs(d/se)))

n = U.grp.value_counts()
srm = stats.chisquare(n.values).pvalue
city_p = stats.chi2_contingency(pd.crosstab(U.city, U.grp))[1]
signup_p = stats.mannwhitneyu(pd.to_datetime(C.signup_date).astype("int64"), pd.to_datetime(T.signup_date).astype("int64")).pvalue
bal = pd.DataFrame([diff("pre_orders"), diff("pre_gmv")])
eff = pd.DataFrame([diff(c) for c in ["conv","night_orders","day_orders","all_orders","cm","cm_r"]] +
    [ratio(night,"gmv","night_aov"), ratio(post,"gmv","all_aov"), ratio(night,"cm","night_cm_per_order_pre_store")])
store_total = float(con.execute("select sum(store_cost) from store_nights").fetchone()[0])

# novelty: weekly lift in night orders per assigned user
rows = []
for w in sorted(night.week.unique()):
    nw = night[night.week == w]
    C_, T_ = [per_user(nw).reindex(g.index).fillna(0) for g in (C, T)]
    d = T_.mean()-C_.mean(); se = np.sqrt(T_.var()/len(T_)+C_.var()/len(C_))
    rows.append(dict(week=w, control=C_.mean(), free=T_.mean(), lift_pct=100*d/C_.mean(),
                     lo=100*(d-1.96*se)/C_.mean(), hi=100*(d+1.96*se)/C_.mean()))
wk = pd.DataFrame(rows)
trend = stats.linregress(wk.week, wk.lift_pct)

# unit economics by hour band x city
band = lambda h: "00-04 night" if h < 4 else "04-12 morning" if h < 12 else "12-17 afternoon" if h < 17 else "17-22 evening" if h < 22 else "22-24 late"
post = post.assign(band=post.hr.map(band))
sn = con.execute("select city, sum(store_cost) store from store_nights group by 1").df().set_index("city").store.astype(float)
ue = post.groupby(["band","city"]).agg(orders=("gmv","size"), gmv=("gmv","sum"), discount=("discount","sum"), net_revenue=("net_revenue","sum"),
      rider=("rider_cost","sum"), packaging=("packaging","sum"), refund=("refund","sum"))
ue["store"] = [sn[c] if b == "00-04 night" else 0 for b, c in ue.index]
def finish(t):
    t = t.copy(); t["cm"] = t.net_revenue-t.rider-t.packaging-t.store
    cols = ["gmv","discount","net_revenue","rider","packaging","store","cm","refund"]
    t[cols] = t[cols].div(t.orders, axis=0); return t.round(2)
ue_city, ue_band = finish(ue), finish(ue.groupby("band").sum())

# night margin by group and week
ng = night.groupby("grp").agg(n=("cm","size"), pre_store=("cm","mean"), fee=("delivery_fee","mean"), disc=("discount","mean"), gmv=("gmv","mean"))
weekly = night.groupby("week").agg(orders=("cm","size"), cm=("cm","sum"))
weekly["cm_per_order"] = (weekly.cm - 16*7*2300)/weekly.orders
weekly["orders_per_store_night"] = weekly.orders/(16*7)
pre_store = night.cm.mean()
breakeven = dict(now=len(night)/(store_total/2300), needed=2300/pre_store, needed_after_refunds=2300/night.cm_r.mean(),
                 store_per_order=store_total/len(night), pre_store=pre_store, total_night_loss=night.cm.sum()-store_total,
                 total_night_loss_after_refunds=night.cm_r.sum()-store_total)
# scenario: every night order earns the control group's pre-store margin (same volume as control)
rate_c = len(night[night.grp=="control"])/len(C)
vol = rate_c*len(U)
breakeven["all_paid_cm_per_order"] = ng.loc["control","pre_store"] - store_total/vol
breakeven["all_paid_total"] = vol*ng.loc["control","pre_store"] - store_total

# bonus 1: night users and day orders (observational vs randomised)
U["night_user"] = U.night_orders > 0
U["pre_w"], U["post_w"] = U.pre_orders/8, U.day_orders/8
did = U.groupby("night_user")[["pre_w","post_w"]].mean(); did["change"] = did.post_w-did.pre_w
# bonus 2: 4-week night forecast (day-of-week mean x damped level), with holdout backtest
s = night.groupby("d").size().asfreq("D")
def forecast(train, h):
    dow = train.iloc[-28:].groupby(train.iloc[-28:].index.dayofweek).mean()/train.iloc[-28:].mean()
    level = train.iloc[-14:].mean()
    idx = pd.date_range(train.index[-1]+pd.Timedelta(days=1), periods=h)
    return pd.Series(level*dow.reindex(idx.dayofweek).values, index=idx)
mape = float((abs(forecast(s.iloc[:-14],14)-s.iloc[-14:])/s.iloc[-14:]).mean()*100)
fc = forecast(s, 28)
resid = float((forecast(s.iloc[:-14],14)-s.iloc[-14:]).std())
fcw = pd.DataFrame({"week_start":[fc.index[i*7].date() for i in range(4)], "night_orders":[round(fc.iloc[i*7:i*7+7].sum()) for i in range(4)]})
fc.round(0).rename("forecast").to_csv("data/forecast.csv", index_label="d")

if __name__ == "__main__":
    print(n, "SRM p", srm, "city p", city_p, "signup p", signup_p); print(bal.to_string()); print(eff.to_string()); print(wk.to_string()); print(trend.slope, trend.pvalue)
    print(ue_band.to_string()); print(ue_city.loc["00-04 night"].to_string()); print(ng); print(weekly); print(breakeven); print(did, U.night_user.sum()); print(fcw, mape, resid)

# robustness: signup-date imbalance -> regression-adjust (pre-period orders, signup date, city)
U["signup_day"] = (pd.to_datetime(U.signup_date) - pd.Timestamp("2025-06-30")).dt.days
X = pd.get_dummies(U[["pre_orders","pre_gmv","signup_day","city"]], drop_first=True).astype(float); X -= X.mean()
t = (U.grp == "free_delivery").astype(float).values
M = np.column_stack([np.ones(len(U)), t, X.values])
def adjusted(col):
    y = U[col].astype(float).values; inv = np.linalg.inv(M.T@M); b = inv@M.T@y; e = y-M@b
    se = np.sqrt((inv @ (M.T*(e**2)) @ M @ inv)[1,1]); return dict(metric=col, diff=b[1], lo=b[1]-1.96*se, hi=b[1]+1.96*se)
adj = pd.DataFrame([adjusted(c) for c in ["conv","night_orders","all_orders","cm","cm_r"]])
signup = U.groupby("grp").signup_day.mean()

# scenario: everyone pays the fee (control behaviour), fewer night stores in thin cities
plan = {"Bengaluru": 4, "Mumbai": 4, "Hyderabad": 2, "Gurugram": 2}
ctl = night[night.grp == "control"]
sc = []
for city, k in plan.items():
    c = ctl[ctl.city == city]; vol = len(c)/len(C)*len(U)
    for keep in (1.0, 0.9, 0.8):
        v = vol*(keep if k < 4 else 1)
        sc.append(dict(city=city, stores=k, demand_kept=keep, cm_per_order=c.cm.mean()-k*56*2300/v,
                       total=v*c.cm.mean()-k*56*2300, total_after_refunds=v*c.cm_r.mean()-k*56*2300))
sc = pd.DataFrame(sc)
if __name__ == "__main__":
    print(adj.to_string()); print(signup); print(sc.round(1).to_string()); print(sc.groupby("demand_kept")[["total","total_after_refunds"]].sum())
