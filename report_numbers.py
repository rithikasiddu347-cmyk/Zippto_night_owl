"""Prints the report's data-quality counts and city/hour-band margins.
Run after build_data.py, next to analysis.py and the CSVs:  python report_numbers.py"""
import pandas as pd
exec(open('analysis.py').read().split('Q = {')[0])

print(con.execute("""SELECT status, is_test, count(*) AS rows_after_dedup FROM dedup GROUP BY ALL ORDER BY ALL""").df())
print("raw rows:", con.execute("SELECT count(*) FROM orders").fetchone()[0])
print("non-standard city rows:", con.execute(
    "SELECT count(*) FROM orders WHERE city NOT IN ('Mumbai','Bengaluru','Gurugram','Hyderabad')").fetchone()[0])

d = pd.read_parquet('data.parquet')
p = d[d.ts >= '2026-09-28'].copy()
p['band'] = pd.cut(p.hour, [-1, 3, 9, 15, 21, 23], labels=['00-04', '04-10', '10-16', '16-22', '22-24'])
print("\nMargin per order by city and hour band")
print(p.pivot_table(index='city', columns='band', values='margin', observed=True).round(2))

# Projection: night margin per order if everyone behaved like the control group
night = p[p.hour < 4]
control = night[night.grp == 'control']
users = con.execute("SELECT experiment_group FROM experiment_assignment").df().experiment_group.value_counts()
store = 4 * 56 * 2300                       # fixed night store cost per city
now = night.groupby('city').size()
then = control.groupby('city').size() * users.sum() / users['control']
print("\nProjected night margin per order with fee charged to all")
print((control.groupby('city').margin.mean() + store / now - store / then).round(1))
