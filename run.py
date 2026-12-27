"""Rebuild everything: python run.py"""
import re, duckdb, numpy as np, pandas as pd
from scipy import stats
con = duckdb.connect()
con.execute(open('sql/01_clean.sql').read())
res = {}
for f in ['sql/02_questions.sql', 'sql/03_economics.sql']:
    for name, q in re.findall(r'-- name: (\w+)\n(.*?;)', open(f).read(), re.S):
        res[name] = con.execute(q).df()
        res[name].to_csv(f'outputs/{name}.csv', index=False)
        print('\n##', name); print(res[name].to_string(index=False))
o = con.execute('select * from orders_clean').df()
con.execute("COPY orders_clean TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
for t in ['raw', 'std', 'dedup', 'nontest', 'refunds', 'base']:
    print(t, con.execute(f'select count(*) from {t}').fetchone()[0])

# ---- experiment ----
a = con.execute('select e.*, c.city, c.signup_date from exp e join customers c using(customer_id)').df().set_index('customer_id')
def per_user(d, col=None):
    g = d.groupby('customer_id')
    return (g.size() if col is None else g[col].sum()).reindex(a.index, fill_value=0)
o['var_cm'] = o.net_rev - o.rider - o.pack
o['var_cm_ref'] = o.var_cm - o.refund
pre, post = o[~o.post], o[o.post]
night, day = post[post.night], post[~post.night]
T = a.experiment_group == 'free_delivery'
rows = []
def test(name, x):
    t, c = x[T].astype(float), x[~T].astype(float)
    d = t.mean() - c.mean(); se = np.sqrt(t.var()/len(t) + c.var()/len(c))
    rows.append([name, c.mean(), t.mean(), d, d-1.96*se, d+1.96*se, 100*d/c.mean(), 2*stats.norm.sf(abs(d/se))])
def ratio(name, d, col):  # per-order metric, clustered by user (delta method)
    y, n = per_user(d, col), per_user(d)
    est, var = [], []
    for m in [~T, T]:
        r = y[m].sum()/n[m].sum(); z = y[m]-r*n[m]
        est.append(r); var.append(z.var()/m.sum()/n[m].mean()**2)
    d_, se = est[1]-est[0], np.sqrt(sum(var))
    rows.append([name, est[0], est[1], d_, d_-1.96*se, d_+1.96*se, 100*d_/est[0], 2*stats.norm.sf(abs(d_/se))])
test('PRE orders/user', per_user(pre)); test('PRE GMV/user', per_user(pre, 'gmv'))
test('PRE signup age (days)', (pd.Timestamp('2026-09-28')-pd.to_datetime(a.signup_date)).dt.days)
test('Night conversion (share of users)', per_user(night) > 0)
test('Night orders/user', per_user(night))
ratio('Night AOV', night, 'gmv')
ratio('Night variable CM/order', night, 'var_cm')
test('Night variable CM/user', per_user(night, 'var_cm'))
test('Night variable CM/user after refunds', per_user(night, 'var_cm_ref'))
test('Day orders/user', per_user(day))
test('All orders/user', per_user(post))
test('All variable CM/user', per_user(post, 'var_cm'))
ex = pd.DataFrame(rows, columns='metric control free diff ci_low ci_high lift_pct p'.split())
ex.to_csv('outputs/experiment.csv', index=False); print('\n', ex.to_string(index=False))
print('arms', T.sum(), (~T).sum(), 'SRM p', stats.binomtest(int(T.sum()), len(a)).pvalue,
      'city balance p', stats.chi2_contingency(pd.crosstab(a.city, T))[1])
w = []
for wk in range(9, 17):
    x = per_user(night[night.week == wk]); t, c = x[T], x[~T]
    r = t.mean()/c.mean(); se = r*np.sqrt(t.var()/len(t)/t.mean()**2 + c.var()/len(c)/c.mean()**2)
    w.append([wk, c.mean(), t.mean(), 100*(r-1), 100*(r-1-1.96*se), 100*(r-1+1.96*se), 100*se])
w = pd.DataFrame(w, columns='week control free lift_pct lo hi se'.split())
w.to_csv('outputs/novelty.csv', index=False); print(w.to_string(index=False))
W = 1/w.se**2; X = w.week-np.average(w.week, weights=W)
slope = (W*X*w.lift_pct).sum()/(W*X**2).sum(); sse = np.sqrt(1/(W*X**2).sum())
print('novelty slope pp/week', slope, sse, 2*stats.norm.sf(abs(slope/sse)))

# ---- habit: do night users order more by day? ----
users = night.customer_id.unique(); is_n = pd.Series(a.index.isin(users), index=a.index)
h = pd.DataFrame({'night_user': is_n, 'pre_day_per_week': per_user(pre[~pre.night])/8, 'post_day_per_week': per_user(day)/8}).groupby('night_user').mean()
h.to_csv('outputs/habit.csv'); print(h)
first = night.groupby('customer_id').week.min(); cohort = first[first <= 10].index
print('cohort', len(cohort), 'ordering at night wk15-16', night[night.week >= 15].customer_id.isin(cohort).pipe(lambda s: night[night.week >= 15][s].customer_id.nunique())/len(cohort))

# ---- scenarios, 8-week totals ----
cost = con.execute('select sum(cost) from store_cost').fetchone()[0]
sc = []
for label, m in [('As run (50/50)', None), ('Charge Rs 25 to everyone', ~T), ('Free night delivery for everyone', T)]:
    d = night if m is None else night[night.customer_id.isin(a.index[m])]
    k = 1 if m is None else len(a)/m.sum()
    sc.append([label, len(d)*k, d.var_cm.sum()*k, cost, d.var_cm.sum()*k-cost, d.var_cm_ref.sum()*k-cost])
sc = pd.DataFrame(sc, columns='scenario night_orders variable_cm store_cost profit profit_after_refunds'.split())
sc.to_csv('outputs/scenarios.csv', index=False); print(sc.to_string(index=False))
ctrl = night[night.grp == 'control']
for fee in [25, 35, 45]:
    print('fee', fee, 'breakeven orders/store-night', 2300/(ctrl.var_cm.mean()+fee-25))
print('empty store-nights', 16*56 - len(night.assign(d=night.ts_ist.dt.date)[['store_id','d']].drop_duplicates()))

# ---- bonus: 4-week night demand forecast (damped recent trend x weekday mix) ----
daily = night.groupby(night.ts_ist.dt.normalize()).size()
weekly = daily.resample('7D', origin=daily.index.min()).sum()
dow = daily.groupby(daily.index.dayofweek).mean(); dow /= dow.sum()
def fc(hist, h):
    s = np.polyfit(range(4), hist[-4:], 1)[0]
    return [np.mean(hist[-2:]) + s*sum(0.6**i for i in range(1, k+1)) for k in range(1, h+1)]
err = [abs(fc(weekly.values[:i], 1)[0]/weekly.values[i]-1) for i in range(4, 8)]
f = pd.DataFrame({'week': range(17, 21), 'night_orders': np.round(fc(weekly.values, 4))})
f.to_csv('outputs/forecast.csv', index=False)
print(weekly.values, f.to_string(index=False), 'backtest MAPE', np.mean(err), dow.round(3).to_dict())

# ---- decision: per city, 8 weeks, everyone pays Rs 25 (control arm scaled up) ----
k = len(a)/(~T).sum()
cs = ctrl.groupby('city')[['var_cm','var_cm_ref']].sum()*k
cs['store_cost'] = con.execute('select city, cost from store_cost').df().set_index('city').cost
cs['profit'] = cs.var_cm - cs.store_cost; cs['profit_after_refunds'] = cs.var_cm_ref - cs.store_cost
cs.round().to_csv('outputs/city_fee25.csv'); print(cs.round()); print(cs.loc[['Bengaluru','Mumbai']].sum().round())
