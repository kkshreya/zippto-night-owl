"""Independent pandas rebuild of headline numbers (no shared SQL)."""
import pandas as pd
o = pd.read_csv("data/raw/orders.csv", low_memory=False)
z = o.created_at.str.endswith("Z")
t = pd.to_datetime(o.created_at.str.rstrip("Z").str.replace("T", " "))
o["ist"] = t.where(~z, t + pd.Timedelta("5h30min"))
o = o.drop_duplicates("order_id"); o = o[o.customer_id != "C_TEST_QA"]
d = o[o.status == "DELIVERED"]; p = d[d.ist >= "2026-09-28"]; h = p.ist.dt.hour; n = p[h < 4]
rider = h[h < 4].map(pd.read_csv("data/raw/cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order)
cm = (0.22*(n.gmv-n.discount) + n.delivery_fee - rider - 7).sum() - 16*56*2300
print("delivered", len(d), "| night share", round(100*len(n)/len(p), 2), "| night CM/order", round(cm/len(n), 2), "| UTC rows", z.sum())
