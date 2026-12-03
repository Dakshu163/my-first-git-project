import os
import pandas as pd
import plotly.express as px
import snowflake.connector
import streamlit as st

st.set_page_config(page_title="Neuro-Biometric EEG Lakehouse", layout="wide")
st.title("🧠 Sleep Architecture & EEG Biometric Analytics")
st.caption("Medallion Lakehouse (Snowflake + dbt) | Privacy-Masked Clinical View (`NEURO_BI_ANALYST`)")

@st.cache_data(ttl=300)
def run_query(sql: str) -> pd.DataFrame:
    conn = snowflake.connector.connect(
        account="DCUYNDN-HJ87912",
        user="DAKSHU",
        password=os.environ["SNOWFLAKE_PASSWORD"],
        role="NEURO_BI_ANALYST",  # Enforces Dynamic Data Masking automatically!
        warehouse="COMPUTE_WH",
        database="NEURO_CAPSTONE_DB",
        schema="GOLD",
    )
    df = pd.read_sql(sql, conn)
    conn.close()
    return df

# 1. Top KPI Metrics
kpi_df = run_query("""
    SELECT
        (SELECT COUNT(*) FROM NEURO_CAPSTONE_DB.GOLD.FCT_EEG_SESSIONS) AS clean_epochs,
        (SELECT COUNT(*) FROM NEURO_CAPSTONE_DB.GOLD.QUARANTINE_EEG_ANOMALIES) AS quarantined_epochs,
        (SELECT COUNT(*) FROM NEURO_CAPSTONE_DB.GOLD.DIM_SUBJECTS) AS total_subjects
""")

clean_cnt = int(kpi_df["CLEAN_EPOCHS"].iloc[0])
quar_cnt = int(kpi_df["QUARANTINED_EPOCHS"].iloc[0])
total_cnt = clean_cnt + quar_cnt
pass_rate = round((clean_cnt / total_cnt) * 100, 1) if total_cnt else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Validated Gold Epochs", f"{clean_cnt:,}")
col2.metric("Quarantined Artifacts", f"{quar_cnt:,}")
col3.metric("Data Quality Pass Rate", f"{pass_rate}%")
col4.metric("Anonymized Subjects", int(kpi_df["TOTAL_SUBJECTS"].iloc[0]))

st.divider()

# 2. Chart 1 & Chart 2 Side-by-Side
left_col, right_col = st.columns(2)

with left_col:
    st.subheader("Sleep Architecture by Age Cohort")
    sleep_df = run_query("""
        SELECT
            s.AGE_GROUP,
            b.STATE_NAME,
            COUNT(*) AS EPOCH_COUNT
        FROM NEURO_CAPSTONE_DB.GOLD.FCT_EEG_SESSIONS f
        JOIN NEURO_CAPSTONE_DB.GOLD.DIM_SUBJECTS s ON f.SUBJECT_ID = s.SUBJECT_ID
        JOIN NEURO_CAPSTONE_DB.GOLD.DIM_BRAIN_STATES b ON f.BRAIN_STATE_ID = b.BRAIN_STATE_ID
        GROUP BY 1, 2
        ORDER BY 1
    """)
    fig_sleep = px.bar(
        sleep_df, x="AGE_GROUP", y="EPOCH_COUNT", color="STATE_NAME",
        barmode="stack", labels={"AGE_GROUP": "Age Cohort", "EPOCH_COUNT": "30s Epochs"}
    )
    st.plotly_chart(fig_sleep, use_container_width=True)

with right_col:
    st.subheader("Quarantined Sensor Anomalies by Failure Reason")
    quar_df = run_query("""
        SELECT
            WEARABLE_DEVICE,
            FAILURE_REASON,
            COUNT(*) AS ANOMALY_COUNT
        FROM NEURO_CAPSTONE_DB.GOLD.QUARANTINE_EEG_ANOMALIES
        GROUP BY 1, 2
    """)
    fig_quar = px.bar(
        quar_df, x="WEARABLE_DEVICE", y="ANOMALY_COUNT", color="FAILURE_REASON",
        barmode="group", labels={"WEARABLE_DEVICE": "Device", "ANOMALY_COUNT": "Quarantined Epochs"}
    )
    st.plotly_chart(fig_quar, use_container_width=True)

# 3. Live Governance Proof Table (Shows ***MASKED_PHI***)
st.subheader("Governance & Privacy Audit: `DIM_SUBJECTS` (Viewed as `NEURO_BI_ANALYST`)")
subjects_df = run_query("SELECT * FROM NEURO_CAPSTONE_DB.GOLD.DIM_SUBJECTS LIMIT 10")
st.dataframe(subjects_df, use_container_width=True)