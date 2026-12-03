# 🧠 Neuro-Biometric EEG Lakehouse (Snowflake, dbt, Airflow, & Streamlit)

An end-to-end clinical data engineering pipeline that ingests overnight polysomnography (EEG) recordings, enforces HIPAA/GDPR-grade PII governance, isolates sensor artifacts into a quarantine layer, and serves privacy-masked sleep architecture analytics.

## 🏗️ Architecture & Tech Stack
* **Data Warehouse:** Snowflake (`BRONZE`, `SILVER`, `GOLD` Medallion Architecture)
* **Ingestion:** Python (`mne`, `faker`, `snowflake-connector-python`) — 32,824 30-second EEG epochs across 12 subjects
* **Transformation & Testing:** `dbt-core` & `dbt-snowflake` (Star Schema + 17 automated schema/data quality tests)
* **Governance & Security:** Deterministic `SHA-256` subject hashing in Silver + Snowflake Role-Based Access Control (`NEURO_BI_ANALYST`) & Dynamic Data Masking (`***MASKED_PHI***`) on `CLINIC_CITY`
* **Orchestration & CI/CD:** Apache Airflow (`@daily` DAG in Docker) + GitHub Actions (`ruff` linting & `dbt parse`)
* **Analytics & BI:** Streamlit interactive dashboard (`dashboard/app.py`) + Power BI Desktop DirectQuery/Import ready

## 📊 Data Quality & Quarantine Results
* **Total Raw Epochs Ingested (`BRONZE`):** 32,824
* **Validated Clinical Epochs (`GOLD.FCT_EEG_SESSIONS`):** 22,637 (`69.0%` pass rate)
* **Quarantined Sensor Artifacts (`GOLD.QUARANTINE_EEG_ANOMALIES`):** 10,187 (`31.0%` isolated for voltage spikes / zero-signal dropouts)

## 🚀 Quickstart
1. Provision Snowflake schemas, roles, and masking policies via `snowflake_ddl/01_setup_db_and_masking.sql`.
2. Ingest EEG data into `BRONZE`: `python scripts/01_fetch_and_ingest_eeg.py`.
3. Build Silver/Gold models & run tests: `cd dbt_project && dbt run && dbt test`.
4. Attach RBAC & Dynamic Data Masking: run `snowflake_ddl/02_apply_rbac_and_masking.sql`.
5. Launch the clinical dashboard: `streamlit run dashboard/app.py`.