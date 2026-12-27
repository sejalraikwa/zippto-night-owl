-- DuckDB. Run from the repo root (run.py does this).
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/raw/orders.csv', header=true, types={'created_at':'VARCHAR','city':'VARCHAR','promo_code':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'data/raw/stores.csv';
CREATE OR REPLACE TABLE customers AS SELECT * FROM 'data/raw/customers.csv';
CREATE OR REPLACE TABLE exp AS SELECT * FROM 'data/raw/experiment_assignment.csv';
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM 'data/raw/cost_rider_by_hour.csv';
CREATE OR REPLACE TABLE costs AS SELECT gross_margin_on_goods gm, packaging_cost_per_order pack, night_store_cost_per_store_per_night_inr night_cost FROM read_json_auto('data/raw/cost_sheet.json');
-- IST timestamps (legacy_pos is UTC, marked Z) and canonical city names
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts_ist,
  CASE lower(trim(city)) WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city
FROM raw;
CREATE OR REPLACE TABLE dedup AS SELECT * FROM std QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system, ts_ist)=1;
CREATE OR REPLACE TABLE nontest AS SELECT * FROM dedup WHERE NOT is_test;
CREATE OR REPLACE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund FROM nontest WHERE status='REFUNDED' GROUP BY 1;
CREATE OR REPLACE TABLE base AS
SELECT o.order_id,o.customer_id,o.store_id,o.city,o.ts_ist, hour(o.ts_ist) hr,
  hour(o.ts_ist)<4 AS night, o.ts_ist>=TIMESTAMP '2026-09-28' AS post,
  1+date_diff('day',DATE '2026-08-03',CAST(o.ts_ist AS DATE))//7 AS week,
  e.experiment_group grp, o.gmv,o.discount,o.delivery_fee,o.promo_code,
  coalesce(r.refund,0) refund, (o.delivered_minutes<=o.promised_minutes)::INT ontime,
  c.gm*(o.gmv-o.discount)+o.delivery_fee AS net_rev, rc.rider_cost_per_order rider, c.pack
FROM nontest o CROSS JOIN costs c
JOIN rider_cost rc ON rc.hour=hour(o.ts_ist)
LEFT JOIN refunds r USING(order_id) LEFT JOIN exp e USING(customer_id)
WHERE o.status='DELIVERED';
-- Night store cost: every night-enabled store, every night from launch, empty nights included
CREATE OR REPLACE TABLE store_cost AS
SELECT s.city, count(*)*(SELECT date_diff('day',DATE '2026-09-28',max(CAST(ts_ist AS DATE)))+1 FROM base)*(SELECT night_cost FROM costs) AS cost
FROM stores s WHERE s.night_enabled GROUP BY 1;
CREATE OR REPLACE TABLE orders_clean AS
WITH n AS (SELECT city,count(*) n FROM base WHERE night AND post GROUP BY 1)
SELECT b.*, CASE WHEN b.night AND b.post THEN s.cost/n.n ELSE 0 END AS store_alloc,
  b.net_rev-b.rider-b.pack-CASE WHEN b.night AND b.post THEN s.cost/n.n ELSE 0 END AS cm
FROM base b LEFT JOIN n USING(city) LEFT JOIN store_cost s USING(city);
