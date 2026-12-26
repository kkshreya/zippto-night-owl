-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv),2) AS gmv, round(sum(refund),2) AS refunds, round(sum(gmv-refund),2) AS net_gmv
FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT count(*) FILTER (is_night) AS night, count(*) AS total, round(100.0*avg(is_night::INT),2) AS night_pct FROM orders WHERE since_launch;
-- Q4
SELECT is_night, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT is_night, round(100*avg(on_time),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6
WITH m AS (SELECT is_night, count(*) n, sum(net_revenue-rider_cost-packaging) v, sum(refund) refund FROM orders WHERE since_launch GROUP BY 1),
s AS (SELECT sum(store_cost) cost FROM store_nights)
SELECT is_night, n, round((v - CASE WHEN is_night THEN cost ELSE 0 END)/n,2) AS cm_per_order,
  round((v - refund - CASE WHEN is_night THEN cost ELSE 0 END)/n,2) AS cm_per_order_after_refunds
FROM m, s ORDER BY is_night DESC;
-- Q7
WITH m AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) v FROM orders WHERE since_launch AND is_night GROUP BY 1),
s AS (SELECT city, sum(store_cost) cost FROM store_nights GROUP BY 1)
SELECT city, n, round((v-cost)/n,2) AS cm_per_night_order FROM m JOIN s USING (city) ORDER BY cm_per_night_order;
-- Q8
WITH c AS (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (n>=2) AS repeaters, round(100.0*avg((n>=2)::INT),2) AS repeat_pct FROM c;
-- Q9
SELECT is_night, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM stamped)-(SELECT count(*) FROM dedup) AS duplicates_removed,
  count(*) FILTER (status<>'REFUNDED') AS order_rows, count(*) FILTER (status='REFUNDED') AS refund_rows
FROM (SELECT status, row_number() OVER (PARTITION BY order_id) rn FROM stamped) WHERE rn>1;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH n AS (SELECT grp, count(*) night_orders FROM orders WHERE since_launch AND is_night GROUP BY 1),
u AS (SELECT experiment_group grp, count(*) users FROM assign GROUP BY 1),
r AS (SELECT grp, users, night_orders, night_orders*1.0/users AS per_user FROM n JOIN u USING (grp))
SELECT grp, users, night_orders, round(per_user,4) AS night_orders_per_user,
  round(100*(per_user / max(per_user) FILTER (grp='control') OVER () - 1),2) AS lift_pct FROM r ORDER BY grp;
