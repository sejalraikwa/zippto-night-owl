-- name: by_band_city
SELECT city, CASE WHEN hr<2 THEN '00-02' WHEN hr<4 THEN '02-04' WHEN hr<12 THEN '04-12' WHEN hr<18 THEN '12-18' ELSE '18-24' END band,
 count(*) orders, round(avg(gmv),1) aov, round(avg(net_rev),2) net_rev, round(avg(rider),2) rider, round(avg(pack),2) pack,
 round(avg(store_alloc),2) store, round(avg(cm),2) cm, round(avg(cm-refund),2) cm_after_refunds
FROM orders_clean WHERE post GROUP BY ALL ORDER BY 1,2;
-- name: waterfall
SELECT night, count(*) orders, avg(gmv) gmv, avg(discount) discount, avg(gmv-discount)*0.22 margin, avg(delivery_fee) fee, avg(net_rev) net_rev,
 avg(rider) rider, avg(pack) pack, avg(store_alloc) store, avg(cm) cm, avg(refund) refund, avg(cm-refund) cm_after_refunds FROM orders_clean WHERE post GROUP BY 1 ORDER BY 1;
-- name: by_store
SELECT city, store_id, count(*) night_orders, round(count(*)/56.0,1) per_night, round(sum(net_rev-rider-pack)-56*2300) night_profit_inr FROM orders_clean WHERE post AND night GROUP BY 1,2 ORDER BY night_profit_inr;
-- name: weekly
SELECT week, count(*) FILTER (night) night_orders, count(*) FILTER (NOT night) day_orders, avg(cm) FILTER (night) night_cm FROM orders_clean GROUP BY 1 ORDER BY 1;
