"""Zippto Night Owl: cleaning + 12 questions. Run in the folder that has the CSV files:  python analysis.py"""
import duckdb
con = duckdb.connect()

# 1) Load raw data
for t in ['orders', 'stores', 'experiment_assignment', 'cost_rider_by_hour']:
    con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv('{t}.csv', header=true, "
                + ("types={'created_at':'VARCHAR'}" if t == 'orders' else "sample_size=-1") + ")")

# 2) Clean: timestamps to IST, one city spelling, then remove duplicates and test orders
con.execute("""
CREATE TABLE std AS
SELECT order_id, customer_id, store_id, status, gmv, discount, delivery_fee,
       promised_minutes, delivered_minutes, is_test,
       CASE WHEN source_system = 'legacy_pos'          -- legacy_pos is stamped in UTC
            THEN strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL '330 minutes'
            ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S') END AS ts,
       CASE WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai'
            WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
            WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
            WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' END AS city
FROM orders;

CREATE TABLE dedup AS
SELECT * FROM std QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY ts) = 1;

-- refund rows are negative rows with id '<order_id>-R'
CREATE TABLE refunds AS
SELECT regexp_replace(order_id, '-R$', '') AS order_id, -sum(gmv) AS refunded
FROM dedup WHERE status = 'REFUNDED' GROUP BY 1;

CREATE TABLE clean AS
SELECT d.*, coalesce(r.refunded, 0) AS refunded,
       hour(d.ts) < 4 AS night,
       d.ts >= TIMESTAMP '2026-09-28' AS post,
       0.22 * (d.gmv - d.discount) + d.delivery_fee - c.rider_cost_per_order - 7 AS margin_before_store
FROM dedup d
LEFT JOIN refunds r USING (order_id)
JOIN cost_rider_by_hour c ON c.hour = hour(d.ts)
WHERE d.status = 'DELIVERED' AND NOT d.is_test;

-- night store cost: every night-enabled store, every night since launch (even with 0 orders)
CREATE TABLE store_cost AS
SELECT s.city, count(*) * 2300.0 * (SELECT date_diff('day', DATE '2026-09-28', max(ts)::DATE) FROM clean
                                   WHERE ts < TIMESTAMP '2026-11-23') + count(*) * 2300.0 AS cost
FROM stores s WHERE s.night_enabled GROUP BY s.city;
""")

Q = {
 1: "SELECT count(*) AS delivered_orders FROM clean",
 2: "SELECT city, round(sum(gmv - refunded),2) AS net_gmv FROM clean WHERE post GROUP BY city ORDER BY net_gmv DESC",
 3: "SELECT round(100.0*avg(night::INT),2) AS night_share_pct FROM clean WHERE post",
 4: "SELECT night, round(avg(gmv),2) AS aov FROM clean WHERE post GROUP BY night ORDER BY night",
 5: "SELECT night, round(100.0*avg((delivered_minutes <= promised_minutes)::INT),2) AS on_time_pct FROM clean WHERE post GROUP BY night ORDER BY night",
 6: """SELECT night, round((sum(margin_before_store)
          - CASE WHEN night THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END) / count(*), 2) AS cm_per_order
       FROM clean WHERE post GROUP BY night ORDER BY night""",
 7: """SELECT c.city, round((sum(c.margin_before_store) - any_value(s.cost)) / count(*), 2) AS night_cm_per_order
       FROM clean c JOIN store_cost s USING (city) WHERE post AND night GROUP BY c.city ORDER BY 2""",
 8: """SELECT round(100.0*avg((n >= 2)::INT),2) AS night_repeat_pct
       FROM (SELECT customer_id, count(*) n FROM clean WHERE post AND night GROUP BY 1)""",
 9: "SELECT night, round(100.0*sum(refunded)/sum(gmv),3) AS refund_rate_pct FROM clean WHERE post GROUP BY night ORDER BY night",
 10: "SELECT (SELECT count(*) FROM std) - (SELECT count(*) FROM dedup) AS duplicate_rows_removed",
 11: "SELECT count(*) AS utc_rows FROM orders WHERE created_at LIKE '%Z'",
 12: """WITH u AS (SELECT e.customer_id, e.experiment_group, count(c.order_id) AS n
                   FROM experiment_assignment e
                   LEFT JOIN clean c ON c.customer_id = e.customer_id AND c.post AND c.night
                   GROUP BY 1,2),
       g AS (SELECT experiment_group, avg(n) AS per_user FROM u GROUP BY 1)
       SELECT round(f.per_user,4) AS free_delivery, round(k.per_user,4) AS control,
              round(100*(f.per_user/k.per_user - 1),2) AS lift_pct
       FROM g f, g k WHERE f.experiment_group='free_delivery' AND k.experiment_group='control'""",
}

out = ["# Answer table\n"]
for i, q in Q.items():
    res = con.execute(q).df().to_string(index=False)
    print(f"\nQ{i}\n{res}")
    out.append(f"## Q{i}\n```\n{res}\n```\n```sql\n{q}\n```\n")
open('answers.md', 'w').write("\n".join(out))
