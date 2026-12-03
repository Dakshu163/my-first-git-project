WITH raw_source AS (
    SELECT *
    FROM {{ source('bronze_neuro', 'raw_eeg_epochs') }}
),

deduplicated AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY record_id
            ORDER BY ingested_at DESC
        ) AS rn
    FROM raw_source
),

anonymized_and_enriched AS (
    SELECT
        record_id,
        SHA2(
            CONCAT(
                TRIM(medical_record_number),
                '{{ env_var("PII_HASH_SALT", "neuro_capstone_salt_2026") }}'
            ),
            256
        ) AS subject_id,

        CASE
            WHEN DATEDIFF('year', TRY_TO_DATE(date_of_birth), CURRENT_DATE()) < 30 THEN '18-29'
            WHEN DATEDIFF('year', TRY_TO_DATE(date_of_birth), CURRENT_DATE()) BETWEEN 30 AND 44 THEN '30-44'
            WHEN DATEDIFF('year', TRY_TO_DATE(date_of_birth), CURRENT_DATE()) BETWEEN 45 AND 59 THEN '45-59'
            ELSE '60+'
        END AS age_group,

        clinic_city,
        wearable_device,
        session_id,
        epoch_minute,
        DATEADD('second', epoch_minute * 30, ingested_at) AS epoch_timestamp,
        CAST(ingested_at AS DATE) AS date_id,

        delta_power_uv2,
        theta_power_uv2,
        alpha_power_uv2,
        beta_power_uv2,
        gamma_power_uv2,
        UPPER(TRIM(labeled_state)) AS state_code,

        ROUND(alpha_power_uv2 / NULLIF(beta_power_uv2, 0), 4) AS alpha_beta_relaxation_ratio,
        ROUND(theta_power_uv2 / NULLIF(beta_power_uv2, 0), 4) AS theta_beta_fatigue_index,

        CASE
            WHEN delta_power_uv2 IS NULL OR theta_power_uv2 IS NULL OR alpha_power_uv2 IS NULL
                 OR beta_power_uv2 IS NULL OR gamma_power_uv2 IS NULL
                THEN 'NULL_SENSOR_READING'
            WHEN delta_power_uv2 < 0 OR theta_power_uv2 < 0 OR alpha_power_uv2 < 0
                 OR beta_power_uv2 < 0 OR gamma_power_uv2 < 0
                THEN 'NEGATIVE_POWER_ERROR'
            WHEN delta_power_uv2 > 500 OR theta_power_uv2 > 500 OR alpha_power_uv2 > 500
                 OR beta_power_uv2 > 500 OR gamma_power_uv2 > 500
                THEN 'MUSCLE_ARTIFACT_SPIKE_GT_500UV2'
            ELSE 'VALID'
        END AS quality_status,

        ingested_at
    FROM deduplicated
    WHERE rn = 1
)

SELECT *
FROM anonymized_and_enriched