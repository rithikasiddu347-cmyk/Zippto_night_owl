import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    d = pd.read_parquet("data.parquet")
    d["week"] = pd.to_datetime(d["week"]).dt.strftime("%Y-%m-%d")
    d["band"] = pd.cut(d["hour"], [-1, 3, 9, 15, 21, 23],
                       labels=["Night 00-04", "Morning 04-10", "Midday 10-16", "Evening 16-22", "Late 22-24"]).astype(str)
    return d

d = load()
st.title("Zippto Night Owl")
st.caption("Cleaned, delivered orders. Night delivery launched 28 Sep 2026. "
           "Margin includes night store cost and does not deduct refunds.")

for col, label in [("city", "City"), ("band", "Hour band"), ("week", "Week starting"), ("grp", "Experiment group")]:
    chosen = st.sidebar.multiselect(label, sorted(d[col].dropna().unique()), help="Empty means all")
    if chosen:
        d = d[d[col].isin(chosen)]

if d.empty:
    st.warning("No orders for these filters.")
    st.stop()

def metrics(x):
    per_customer = x.groupby("customer_id").size()
    return {"Orders": len(x), "GMV (₹)": x.gmv.sum(), "AOV (₹)": x.gmv.mean(),
            "Margin / order (₹)": x.margin.mean(), "Repeat rate %": 100 * (per_customer >= 2).mean(),
            "On-time %": 100 * x.on_time.mean()}

for box, (name, value) in zip(st.columns(3) + st.columns(3), metrics(d).items()):
    text = (f"{value:,.0f}" if name == "Orders"
            else f"{value / 1e7:,.2f} Cr" if name == "GMV (₹)" else f"{value:,.2f}")
    box.metric(name, text)

weekly = d.groupby("week").agg(Orders=("order_id", "size"), GMV=("gmv", "sum"),
                               AOV=("gmv", "mean"), Margin_per_order=("margin", "mean"))
choice = st.selectbox("Weekly trend", weekly.columns)
# static chart: mouse scrolling cannot zoom it away
st.altair_chart(alt.Chart(weekly.reset_index()).mark_line(point=True).encode(
    x=alt.X("week:O", title="Week starting"), y=alt.Y(f"{choice}:Q")), use_container_width=True)

st.subheader("Drill-down: city → store → orders")
def table(col):
    return pd.DataFrame({k: metrics(g) for k, g in d.groupby(col)}).T.round(2)

st.dataframe(table("city"))
city = st.selectbox("Pick a city", sorted(d.city.unique()))
d = d[d.city == city]
st.dataframe(table("store_id"))
store = st.selectbox("Pick a store", sorted(d.store_id.unique()))
st.dataframe(d[d.store_id == store].sort_values("ts", ascending=False)
             [["order_id", "ts", "grp", "gmv", "margin", "on_time"]].head(500), hide_index=True)
