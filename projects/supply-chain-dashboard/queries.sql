-- QUERY: overall
SELECT COUNT(*) AS orders,
       ROUND(100.0*AVG(actual_days <= promised_days), 1) AS on_time,
       ROUND(100.0*AVG(actual_days <= promised_days AND fulfilled_qty = ordered_qty), 1) AS otif,
       ROUND(100.0*SUM(fulfilled_qty)/SUM(ordered_qty), 1) AS fill_rate,
       ROUND(AVG(actual_days), 1) AS avg_days
FROM orders;

-- QUERY: suppliers
SELECT supplier, COUNT(*) AS orders,
       ROUND(100.0*AVG(actual_days <= promised_days), 1) AS on_time,
       ROUND(100.0*AVG(actual_days <= promised_days AND fulfilled_qty = ordered_qty), 1) AS otif,
       ROUND(100.0*SUM(fulfilled_qty)/SUM(ordered_qty), 1) AS fill_rate,
       SUM(actual_days > promised_days) AS late,
       ROUND(AVG(MAX(actual_days-promised_days, 0)), 2) AS avg_delay_days
FROM orders GROUP BY supplier ORDER BY otif, supplier;

-- QUERY: monthly
SELECT SUBSTR(date,1,7) AS month, COUNT(*) AS orders,
       ROUND(100.0*AVG(actual_days <= promised_days AND fulfilled_qty = ordered_qty), 1) AS otif,
       ROUND(100.0*AVG(actual_days <= promised_days), 1) AS on_time
FROM orders GROUP BY month ORDER BY month;

-- QUERY: exceptions
SELECT CASE WHEN actual_days <= promised_days AND fulfilled_qty = ordered_qty THEN 'On time and in full'
            WHEN actual_days > promised_days AND fulfilled_qty = ordered_qty THEN 'Late only'
            WHEN actual_days <= promised_days AND fulfilled_qty < ordered_qty THEN 'Short shipment only'
            ELSE 'Late and short shipment' END AS outcome, COUNT(*) AS orders
FROM orders GROUP BY outcome ORDER BY orders DESC;

-- QUERY: stock
SELECT sku, category, supplier, on_hand, reorder_point,
       on_hand-reorder_point AS buffer_units,
       ROUND(1.0*on_hand/avg_daily_demand, 1) AS days_cover,
       CASE WHEN on_hand <= reorder_point THEN 'Review' ELSE 'Above threshold' END AS status
FROM inventory ORDER BY buffer_units, sku;
