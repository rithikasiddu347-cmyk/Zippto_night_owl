"""Experiment readout. Keep in the same folder as analysis.py and the CSVs:  python experiment.py"""
import numpy as np, pandas as pd
from scipy import stats
exec(open('analysis.py').read().split('Q = {')[0])   # reuse the same cleaning

c = con.execute("SELECT * FROM clean").df()
u = con.execute("SELECT customer_id, experiment_group AS g FROM experiment_assignment").df().set_index('customer_id')

def per_user(df):
    a = df.groupby('customer_id').agg(orders=('order_id','size'), margin=('margin_before_store','sum'))
    return u.join(a).fillna({'orders':0,'margin':0})

def compare(name, f, k):              # difference = free minus control, 95% CI, p-value (Welch)
    d = f.mean() - k.mean()
    se = np.sqrt(f.var()/len(f) + k.var()/len(k))
    p = stats.ttest_ind(f, k, equal_var=False).pvalue
    print(f"{name:32s} free={f.mean():9.4f} control={k.mean():9.4f} diff={d:8.4f} "
          f"CI=[{d-1.96*se:.4f}, {d+1.96*se:.4f}] p={p:.4g}")

def split(t, col):
    return t[t.g=='free_delivery'][col], t[t.g=='control'][col]

n = u.g.value_counts()
print("Group sizes", n.to_dict(), "sample ratio p =", round(stats.chisquare(n.values).pvalue, 3))

print("\n--- Randomisation check: BEFORE launch ---")
pre = per_user(c[~c.post])
compare("orders per user", *split(pre,'orders'))
compare("margin per user", *split(pre,'margin'))
compare("AOV", *[c[~c.post & c.customer_id.isin(u[u.g==g].index)].groupby('customer_id').gmv.mean() for g in ['free_delivery','control']])

print("\n--- Effect: night, since launch ---")
night = c[c.post & c.night]
t = per_user(night); t['conv'] = (t.orders>0).astype(float)
compare("conversion (any night order)", *split(t,'conv'))
compare("night orders per user", *split(t,'orders'))
compare("night margin per user", *split(t,'margin'))
night = night.join(u, on='customer_id')
for col, label in [('gmv','AOV per order'), ('margin_before_store','margin per order')]:
    m = night.groupby(['g','customer_id'])[col].mean()   # one value per customer
    compare(label + " (per customer)", m['free_delivery'], m['control'])

print("\n--- All orders (day + night) since launch ---")
a = per_user(c[c.post])
compare("orders per user", *split(a,'orders'))
compare("margin per user", *split(a,'margin'))

print("\n--- Novelty check: night orders per user by week ---")
night['week'] = (night.ts - pd.Timestamp('2026-09-28')).dt.days // 7 + 1
w = night.groupby(['week','g']).size().unstack() / n
w['lift_pct'] = 100*(w.free_delivery/w.control - 1)
print(w.round(4).to_string())
