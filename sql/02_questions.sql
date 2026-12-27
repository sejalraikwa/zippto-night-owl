-- name: q1
SELECT count(*) delivered_orders FROM orders_clean;
-- name: q2
SELECT city, round(sum(gmv-refund)) net_gmv_inr FROM orders_clean WHERE post GROUP BY 1 ORDER BY 2 DESC;
-- name: q3
SELECT round(100*avg(night::INT),2) night_share_pct FROM orders_clean WHERE post;
-- name: q4
SELECT CASE WHEN night THEN 'night' ELSE 'day' END period, round(avg(gmv),2) aov_inr FROM orders_clean WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- name: q5
SELECT CASE WHEN night THEN 'night' ELSE 'day' END period, round(100*avg(ontime),2) on_time_pct FROM orders_clean WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- name: q6
SELECT CASE WHEN night THEN 'night' ELSE 'day' END period, round(avg(cm),2) cm_per_order_inr FROM orders_clean WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- name: q7
SELECT city, round(avg(cm),2) night_cm_per_order_inr FROM orders_clean WHERE post AND night GROUP BY 1 ORDER BY 2;
-- name: q8
SELECT round(100*avg((n>=2)::INT),2) repeat_pct, count(*) night_customers FROM (SELECT customer_id,count(*) n FROM orders_clean WHERE post AND night GROUP BY 1);
-- name: q9
SELECT CASE WHEN night THEN 'night' ELSE 'day' END period, round(100*sum(refund)/sum(gmv),3) refund_rate_pct FROM orders_clean WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- name: q10
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) duplicate_rows_removed;
-- name: q11
SELECT count(*) utc_raw_rows FROM raw WHERE created_at LIKE '%Z';
-- name: q12
WITH u AS (SELECT e.experiment_group grp, e.customer_id, count(o.order_id) n FROM exp e LEFT JOIN orders_clean o ON o.customer_id=e.customer_id AND o.post AND o.night GROUP BY 1,2)
SELECT grp, count(*) users, sum(n) night_orders, round(avg(n),4) night_orders_per_user,
  round(100*(avg(n)/(SELECT avg(n) FROM u WHERE grp='control')-1),2) lift_pct FROM u GROUP BY 1 ORDER BY 1;
