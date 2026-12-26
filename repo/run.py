"""Build the clean tables, run the 12 questions, export the dashboard extract."""
import duckdb, re, pathlib
con = duckdb.connect()
con.execute(pathlib.Path("sql/01_clean.sql").read_text())
text = pathlib.Path("sql/02_questions.sql").read_text()
for label, q in re.findall(r"-- (Q\d+)\n(.*?);", text, re.S):
    print(label); print(con.execute(q).df().to_string(index=False))
con.execute("COPY (SELECT order_id,customer_id,store_id,city,d,week,hr,grp,gmv,discount,delivery_fee,refund,on_time,net_revenue,rider_cost,packaging FROM orders) TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
con.execute("COPY store_nights TO 'data/store_nights.csv' (HEADER)")
