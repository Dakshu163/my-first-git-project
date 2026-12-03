SELECT
    subject_id,
    age_group,
    clinic_city,
    wearable_device,
    ROUND(AVG(theta_beta_fatigue_index), 4) AS baseline_fatigue_idx
FROM {{ ref('stg_eeg_epochs') }}
WHERE quality_status = 'VALID'
GROUP BY 1, 2, 3, 4