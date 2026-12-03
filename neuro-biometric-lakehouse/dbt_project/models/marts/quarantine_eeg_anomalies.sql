SELECT
    MD5(CONCAT(record_id, quality_status)) AS quarantine_id,
    record_id AS raw_record_id,
    subject_id,
    wearable_device,
    quality_status AS failure_reason,
    GREATEST(
        COALESCE(delta_power_uv2, 0),
        COALESCE(theta_power_uv2, 0),
        COALESCE(alpha_power_uv2, 0),
        COALESCE(beta_power_uv2, 0),
        COALESCE(gamma_power_uv2, 0)
    ) AS peak_microvolt_value,
    ingested_at AS quarantined_at
FROM {{ ref('stg_eeg_epochs') }}
WHERE quality_status != 'VALID'