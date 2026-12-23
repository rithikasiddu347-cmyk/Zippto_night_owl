"""Creates data.parquet for the dashboard (run next to analysis.py and the CSVs)."""
exec(open('analysis.py').read().split('Q = {')[0])   # same cleaning as the answers
con.execute("""
COPY (
  WITH w AS (SELECT *, date_trunc('week', ts)::DATE AS week FROM clean),
  n AS (SELECT city, week, count(*) AS night_orders FROM w WHERE post AND night GROUP BY 1,2),
  sc AS (SELECT city, count(*) * 7 * 2300.0 AS cost FROM stores WHERE night_enabled GROUP BY 1)
  SELECT w.order_id, w.customer_id, w.store_id, w.city, w.ts, w.week, hour(w.ts) AS hour,
         e.experiment_group AS grp, w.gmv, w.refunded,
         (w.delivered_minutes <= w.promised_minutes) AS on_time,
         -- weekly night store cost of a city is shared by that week's night orders
         w.margin_before_store - CASE WHEN w.post AND w.night THEN sc.cost / n.night_orders ELSE 0 END AS margin
  FROM w
  LEFT JOIN experiment_assignment e USING (customer_id)
  LEFT JOIN n ON n.city = w.city AND n.week = w.week
  LEFT JOIN sc ON sc.city = w.city
) TO 'data.parquet' (FORMAT parquet, COMPRESSION zstd)
""")
