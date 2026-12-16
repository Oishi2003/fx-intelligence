import streamlit as st
import pandas as pd
from src.warehouse import connect
st.set_page_config(page_title="FX Intelligence",layout="wide")
st.title("FX Intelligence")
st.caption("Historical reference rates • not live trading quotes")
try:
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM fx_rates ORDER BY day")
        df = pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])
except Exception:
    st.info("Run the pipeline first and verify the database connection.")
    st.stop()
st.metric("Stored observations",len(df))
st.metric("Flagged movements",int(df.anomaly.sum()))
currency = st.selectbox("Currency",sorted(df.currency.unique()))
view = df[df.currency==currency].set_index("day")
st.line_chart(view["rate"])
st.line_chart(view["volatility"])
st.dataframe(view)
