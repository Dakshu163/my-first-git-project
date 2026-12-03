SELECT
    ROW_NUMBER() OVER (ORDER BY state_code) AS brain_state_id,
    state_code,
    CASE state_code
        WHEN 'DEEP_SLEEP_N3' THEN 'Deep Slow-Wave Sleep (Stage N3/N4)'
        WHEN 'REM_SLEEP' THEN 'Rapid Eye Movement Sleep (REM)'
        WHEN 'LIGHT_SLEEP_N2' THEN 'Light Sleep (Stage N2)'
        WHEN 'LIGHT_SLEEP_N1' THEN 'Drowsy Transition Sleep (Stage N1)'
        WHEN 'RELAXED_WAKE' THEN 'Relaxed Wakefulness'
        ELSE 'Unclassified State'
    END AS state_name,
    CASE state_code
        WHEN 'DEEP_SLEEP_N3' THEN 'Delta (0.5-4 Hz)'
        WHEN 'REM_SLEEP' THEN 'Theta (4-8 Hz)'
        WHEN 'LIGHT_SLEEP_N2' THEN 'Theta / Sleep Spindles'
        WHEN 'LIGHT_SLEEP_N1' THEN 'Low-Voltage Mixed Frequency'
        WHEN 'RELAXED_WAKE' THEN 'Alpha (8-13 Hz)'
        ELSE 'Mixed'
    END AS dominant_band,
    CASE
        WHEN state_code IN ('DEEP_SLEEP_N3', 'REM_SLEEP') THEN TRUE
        ELSE FALSE
    END AS is_restorative_flag
FROM (
    SELECT DISTINCT state_code
    FROM {{ ref('stg_eeg_epochs') }}
    WHERE state_code IS NOT NULL
)