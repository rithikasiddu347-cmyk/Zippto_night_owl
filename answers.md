# Answer table

## Q1
```
 delivered_orders
           316981
```
```sql
SELECT count(*) AS delivered_orders FROM clean
```

## Q2
```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```
```sql
SELECT city, round(sum(gmv - refunded),2) AS net_gmv FROM clean WHERE post GROUP BY city ORDER BY net_gmv DESC
```

## Q3
```
 night_share_pct
           16.89
```
```sql
SELECT round(100.0*avg(night::INT),2) AS night_share_pct FROM clean WHERE post
```

## Q4
```
 night    aov
 False 575.30
  True 475.08
```
```sql
SELECT night, round(avg(gmv),2) AS aov FROM clean WHERE post GROUP BY night ORDER BY night
```

## Q5
```
 night  on_time_pct
 False        66.58
  True        80.31
```
```sql
SELECT night, round(100.0*avg((delivered_minutes <= promised_minutes)::INT),2) AS on_time_pct FROM clean WHERE post GROUP BY night ORDER BY night
```

## Q6
```
 night  cm_per_order
 False         97.17
  True        -21.52
```
```sql
SELECT night, round((sum(margin_before_store)
          - CASE WHEN night THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END) / count(*), 2) AS cm_per_order
       FROM clean WHERE post GROUP BY night ORDER BY night
```

## Q7
```
     city  night_cm_per_order
Hyderabad              -52.14
 Gurugram              -50.65
   Mumbai               -9.41
Bengaluru               -1.77
```
```sql
SELECT c.city, round((sum(c.margin_before_store) - any_value(s.cost)) / count(*), 2) AS night_cm_per_order
       FROM clean c JOIN store_cost s USING (city) WHERE post AND night GROUP BY c.city ORDER BY 2
```

## Q8
```
 night_repeat_pct
            85.72
```
```sql
SELECT round(100.0*avg((n >= 2)::INT),2) AS night_repeat_pct
       FROM (SELECT customer_id, count(*) n FROM clean WHERE post AND night GROUP BY 1)
```

## Q9
```
 night  refund_rate_pct
 False            1.810
  True            2.719
```
```sql
SELECT night, round(100.0*sum(refunded)/sum(gmv),3) AS refund_rate_pct FROM clean WHERE post GROUP BY night ORDER BY night
```

## Q10
```
 duplicate_rows_removed
                   3702
```
```sql
SELECT (SELECT count(*) FROM std) - (SELECT count(*) FROM dedup) AS duplicate_rows_removed
```

## Q11
```
 utc_rows
   102224
```
```sql
SELECT count(*) AS utc_rows FROM orders WHERE created_at LIKE '%Z'
```

## Q12
```
 free_delivery  control  lift_pct
        0.7467   0.6501     14.85
```
```sql
WITH u AS (SELECT e.customer_id, e.experiment_group, count(c.order_id) AS n
                   FROM experiment_assignment e
                   LEFT JOIN clean c ON c.customer_id = e.customer_id AND c.post AND c.night
                   GROUP BY 1,2),
       g AS (SELECT experiment_group, avg(n) AS per_user FROM u GROUP BY 1)
       SELECT round(f.per_user,4) AS free_delivery, round(k.per_user,4) AS control,
              round(100*(f.per_user/k.per_user - 1),2) AS lift_pct
       FROM g f, g k WHERE f.experiment_group='free_delivery' AND k.experiment_group='control'
```
