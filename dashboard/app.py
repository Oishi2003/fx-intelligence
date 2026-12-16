import streamlit as st
import pandas as pd
import altair as alt
from src.warehouse import connect

st.set_page_config(page_title="FX Intelligence", page_icon="📈", layout="wide")
st.title("FX Intelligence")
st.caption("Currency analytics | Historical reference rates, not live trading quotes")

def query(sql):
    with connect() as conn, conn.cursor() as cur:
        cur.execute(sql)
        return pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])

try:
    df = query("SELECT * FROM fx_rates ORDER BY day")
except Exception:
    st.error("Cannot read warehouse. Check the database and run the pipeline.")
    st.stop()
if df.empty:
    st.info("Run the pipeline to populate the warehouse.")
    st.stop()
df["day"] = pd.to_datetime(df["day"])
for col in ["rate", "daily_return", "volatility"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df["anomaly"] = df["anomaly"].fillna(False).astype(bool)
st.sidebar.header("Analysis filters")
currency = st.sidebar.selectbox("Currency", sorted(df.currency.unique()))
dates = st.sidebar.date_input("Date range", (df.day.min().date(), df.day.max().date()),
                              min_value=df.day.min().date(), max_value=df.day.max().date())
if len(dates) != 2:
    st.info("Select a start and end date.")
    st.stop()
view = df[(df.currency == currency) & df.day.between(pd.Timestamp(dates[0]), pd.Timestamp(dates[1]))].copy()
view["return_pct"] = view.daily_return * 100
view["volatility_pct"] = view.volatility * 100
a,b,c,d = st.columns(4)
a.metric("Warehouse observations", len(df))
b.metric("Currencies tracked", df.currency.nunique())
c.metric("Flagged movements", int(df.anomaly.sum()))
d.metric("Latest data", df.day.max().strftime("%d %b %Y"))
overview, analysis, operations = st.tabs(["Market overview", "Currency analysis", "Pipeline health"])
with overview:
    st.subheader("Latest reference rates per USD")
    latest = df.sort_values("day").groupby("currency").tail(1).sort_values("currency")
    for col, row in zip(st.columns(len(latest)), latest.itertuples()):
        col.metric(row.currency, f"{row.rate:,.4f}", None if pd.isna(row.daily_return) else f"{row.daily_return*100:+.2f}%")
    st.subheader("Recent flagged movements")
    st.dataframe(df[df.anomaly].sort_values("day", ascending=False), use_container_width=True, hide_index=True)
with analysis:
    st.subheader(f"USD / {currency}")
    if view.empty:
        st.info("No observations for the selected dates.")
    else:
        a,b,c = st.columns(3)
        a.metric("Latest selected rate", f"{view.rate.iloc[-1]:,.4f}")
        b.metric("Period change", f"{(view.rate.iloc[-1]/view.rate.iloc[0]-1)*100:+.2f}%")
        c.metric("Flagged movements in period", int(view.anomaly.sum()))
        line = alt.Chart(view).mark_line(color="#38bdf8").encode(
            x=alt.X("day:T", title="Date"), y=alt.Y("rate:Q", title="Reference rate", scale=alt.Scale(zero=False)),
            tooltip=["day:T", "rate:Q"])
        flags = alt.Chart(view[view.anomaly]).mark_circle(color="#f59e0b", size=90).encode(x="day:T", y="rate:Q", tooltip=["day:T","rate:Q"])
        st.altair_chart((line + flags).interactive().properties(height=320), use_container_width=True)
        left,right = st.columns(2)
        with left:
            st.subheader("Daily change (%)")
            st.bar_chart(view.set_index("day")["return_pct"])
        with right:
            st.subheader("Rolling volatility (%)")
            st.line_chart(view.set_index("day")["volatility_pct"])
        st.dataframe(view.sort_values("day", ascending=False), use_container_width=True, hide_index=True)
        st.download_button("Export selected data", view.to_csv(index=False), "fx_rates.csv", "text/csv")
with operations:
    st.subheader("ETL execution history")
    try:
        audit = query("SELECT * FROM fx_etl_audit ORDER BY run_id DESC")
    except Exception:
        st.info("Audit history unavailable. Run the upgraded pipeline and check database access.")
    else:
        if audit.empty:
            st.info("No audit runs recorded.")
        else:
            a,b,c = st.columns(3)
            a.metric("Recorded runs", len(audit))
            b.metric("Successful runs", int((audit.status == "SUCCESS").sum()))
            c.metric("Latest run status", audit.status.iloc[0])
            st.dataframe(audit, use_container_width=True, hide_index=True)
            st.caption("Warehouse rows processed include historical upserts, not just newly inserted rows.")
            st.bar_chart(audit.sort_values("run_id").set_index("run_id")[["source_record_count", "valid_record_count"]])
