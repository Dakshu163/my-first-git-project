{{
    config(
        materialized='incremental',
        unique_key='eeg_epoch_id',
        incremental_strategy='merge'
    )
}}

WITH clean_epochs AS (
    SELECT *
    FROM {{ ref('stg_eeg_epochs') }}
    WHERE quality_status = 'VALID'
    {% if is_incremental() %}
      AND ingested_at > (SELECT COALESCE(MAX(ingested_at), '1900-01-01') FROM {{ this }})
    {% endif %}
),

states AS (
    SELECT brain_state_id, state_code
    FROM {{ ref('dim_brain_states') }}
)

SELECT
    e.record_id AS eeg_epoch_id,
    e.subject_id,
    s.brain_state_id,
    e.date_id,
    e.session_id,
    e.epoch_minute,
    e.epoch_timestamp,
    e.delta_power_uv2,
    e.theta_power_uv2,
    e.alpha_power_uv2,
    e.beta_power_uv2,
    e.gamma_power_uv2,
    e.alpha_beta_relaxation_ratio,
    e.theta_beta_fatigue_index,
    e.ingested_at
FROM clean_epochs e
LEFT JOIN states s
    ON e.state_code = s.state_code