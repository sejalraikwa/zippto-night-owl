import duckdb, pandas as pd, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    d = duckdb.query("SELECT * FROM 'data/orders_clean.parquet'").df()
    d["band"] = pd.cut(d.hr, [-1, 1, 3, 11, 17, 23], labels=["00-02", "02-04", "04-12", "12-18", "18-24"]).astype(str)
    return d

d = load()
st.title("Zippto Night Owl")
f = d
for col, label in [("city", "City"), ("band", "Hour band (IST)"), ("grp", "Experiment group")]:
    pick = st.sidebar.multiselect(label, sorted(d[col].unique()))
    if pick:
        f = f[f[col].isin(pick)]
lo, hi = st.sidebar.slider("Week (launch = 9)", 1, int(d.week.max()), (9, int(d.week.max())))
f = f[f.week.between(lo, hi)]
refunds = st.sidebar.toggle("Deduct refunds from margin")
f = f.assign(margin=f.cm - f.refund if refunds else f.cm)
if f.empty:
    st.info("No orders match these filters.")
    st.stop()

def summary(g):
    per_customer = g.customer_id.value_counts()
    return pd.Series({"Orders": len(g), "GMV (₹)": g.gmv.sum(), "AOV (₹)": g.gmv.mean(),
                      "Margin/order (₹)": g.margin.mean(), "Repeat rate %": 100 * (per_customer >= 2).mean(),
                      "On-time %": 100 * g.ontime.mean()})

for c, (k, v) in zip(st.columns(6), summary(f).items()):
    c.metric(k, f"{v:,.0f}" if k in ("Orders", "GMV (₹)") else f"{v:,.1f}")

metric = st.selectbox("Weekly trend", ["Orders", "GMV (₹)", "AOV (₹)", "Margin/order (₹)", "Repeat rate %", "On-time %"], index=3)
split = st.radio("Split by", ["night", "city", "grp"], horizontal=True,
                 format_func={"night": "Night / day", "city": "City", "grp": "Experiment group"}.get)
t = pd.DataFrame([{"week": w, "series": ("Night" if s else "Day") if split == "night" else s, metric: summary(g)[metric]}
                  for (w, s), g in f.groupby(["week", split])])
st.line_chart(t, x="week", y=metric, color="series")

st.subheader("Drill down")
path = st.radio("Path", ["City → store", "Hour band → hour"], horizontal=True)
top, leaf = ("city", "store_id") if path == "City → store" else ("band", "hr")
table = lambda x, by: pd.DataFrame({k: summary(g) for k, g in x.groupby(by)}).T.round(1)
st.dataframe(table(f, top), width="stretch")
choice = st.selectbox("Open", sorted(f[top].unique()))
sub = f[f[top] == choice]
st.dataframe(table(sub, leaf), width="stretch")
with st.expander("Orders (first 500)"):
    st.dataframe(sub.head(500)[["order_id", "ts_ist", "store_id", "grp", "gmv", "delivery_fee", "refund", "margin"]], hide_index=True)
st.caption("Margin = 22% × (GMV − discount) + delivery fee − rider − packaging − night store cost. "
           "Store cost (since launch) is spread evenly over each city’s night orders, empty store-nights included.")
