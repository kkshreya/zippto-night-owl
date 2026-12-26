-- DuckDB. Run from the repo root (run.py does it). Raw CSVs live in data/raw/.
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/raw/orders.csv', header=true, all_varchar=true);

CREATE OR REPLACE TABLE stamped AS
SELECT order_id, regexp_replace(order_id,'-R$','') AS parent_id, customer_id, store_id, rider_id,
  CASE lower(trim(city)) WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
       WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai' WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
       WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  -- trailing Z = UTC (legacy_pos); shift to IST (+5:30). app rows are already IST.
  CASE WHEN created_at LIKE '%Z' THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
       ELSE CAST(created_at AS TIMESTAMP) END AS ts_ist,
  source_system, status, CAST(gmv AS DOUBLE) gmv, CAST(discount AS DOUBLE) discount, CAST(delivery_fee AS DOUBLE) delivery_fee,
  promo_code, CAST(promised_minutes AS INT) promised_minutes, CAST(delivered_minutes AS DOUBLE) delivered_minutes,
  lower(is_test)='true' AS is_test
FROM raw;

-- One row per order_id (refund rows carry their own "-R" id). Prefer the app copy.
CREATE OR REPLACE TABLE dedup AS
SELECT * FROM stamped QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system, ts_ist) = 1;

CREATE OR REPLACE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;

CREATE OR REPLACE TABLE rider AS SELECT * FROM read_csv('data/raw/cost_rider_by_hour.csv', header=true);
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('data/raw/stores.csv', header=true);
CREATE OR REPLACE TABLE assign AS SELECT * FROM read_csv('data/raw/experiment_assignment.csv', header=true);
CREATE OR REPLACE TABLE customers AS SELECT * FROM read_csv('data/raw/customers.csv', header=true);

-- One row per delivered order. A refund belongs to its parent order's time, not the refund's own stamp.
CREATE OR REPLACE TABLE orders AS
WITH ref AS (SELECT parent_id, -sum(gmv) AS refund FROM clean WHERE status='REFUNDED' GROUP BY 1)
SELECT o.order_id, o.customer_id, o.store_id, o.city, o.ts_ist, CAST(o.ts_ist AS DATE) AS d,
  hour(o.ts_ist) AS hr, hour(o.ts_ist) < 4 AS is_night,
  o.ts_ist >= TIMESTAMP '2026-09-28' AS since_launch,
  date_diff('day', DATE '2026-08-03', CAST(o.ts_ist AS DATE)) // 7 + 1 AS week,
  a.experiment_group AS grp, o.gmv, o.discount, o.delivery_fee, coalesce(r.refund,0) AS refund,
  (o.delivered_minutes <= o.promised_minutes)::INT AS on_time,
  0.22*(o.gmv-o.discount) + o.delivery_fee AS net_revenue,
  c.rider_cost_per_order::DOUBLE AS rider_cost, 7::DOUBLE AS packaging
FROM clean o
JOIN rider c ON c.hour = hour(o.ts_ist)
LEFT JOIN ref r ON r.parent_id = o.order_id
LEFT JOIN assign a USING (customer_id)
WHERE o.status='DELIVERED';

-- Night store cost: every night-enabled store, every night since launch, orders or not.
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, CAST(g.d AS DATE) AS d, 2300::DOUBLE AS store_cost
FROM stores s CROSS JOIN range(DATE '2026-09-28', DATE '2026-11-23', INTERVAL 1 DAY) g(d)
WHERE s.night_enabled;
