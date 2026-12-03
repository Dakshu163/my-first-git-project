import os
import mne
from mne.datasets.sleep_physionet.age import fetch_data
import numpy as np
import pandas as pd
from faker import Faker
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas

fake = Faker("nl_NL")
Faker.seed(42)
np.random.seed(42)

# MNE requires integer IDs in event_id
ANNOTATION_TO_INT = {
    "Sleep stage W": 1,
    "Sleep stage 1": 2,
    "Sleep stage 2": 3,
    "Sleep stage 3": 4,
    "Sleep stage 4": 6,
    "Sleep stage R": 5,
}

INT_TO_STAGE_LABEL = {
    1: "RELAXED_WAKE",
    2: "LIGHT_SLEEP_N1",
    3: "LIGHT_SLEEP_N2",
    4: "DEEP_SLEEP_N3",
    5: "REM_SLEEP",
    6: "DEEP_SLEEP_N3",
}

BANDS = {
    "DELTA": (0.5, 4.0),
    "THETA": (4.0, 8.0),
    "ALPHA": (8.0, 13.0),
    "BETA": (13.0, 30.0),
    "GAMMA": (30.0, 45.0),
}

def build_real_human_eeg_dataset(num_subjects: int = 12) -> pd.DataFrame:
    # Uses your already-downloaded files in C:\Users\Guest User\mne_data immediately
    paths = fetch_data(subjects=list(range(num_subjects)), recording=[1])
    all_rows = []

    for idx, (psg_path, hyp_path) in enumerate(paths, start=1):
        raw = mne.io.read_raw_edf(
            psg_path, stim_channel="Event marker", misc=["Temp rectal"], preload=True, verbose=False
        )
        annot = mne.read_annotations(hyp_path)
        raw.set_annotations(annot, emit_warning=False)

        events, event_id = mne.events_from_annotations(
            raw, event_id=ANNOTATION_TO_INT, chunk_duration=30.0, verbose=False
        )

        raw.pick(["EEG Fpz-Cz"])
        sfreq = raw.info["sfreq"]
        epochs = mne.Epochs(
            raw, events, event_id=event_id, tmin=0.0, tmax=30.0 - 1.0 / sfreq,
            baseline=None, preload=True, verbose=False
        )
        data_uv = epochs.get_data()[:, 0, :] * 1e6

        mrn = f"NL-NEURO-{30000 + idx}"
        full_name = fake.name()
        email = fake.email()
        dob = fake.date_of_birth(minimum_age=21, maximum_age=79).isoformat()
        city = fake.city()
        device = np.random.choice(["Clinical-PSG", "Muse-S", "Oura-Gen4"])
        session_id = f"PHYSIONET-S{idx:02d}-N1"

        psd, freqs = mne.time_frequency.psd_array_welch(
            data_uv, sfreq=sfreq, fmin=0.5, fmax=45.0, n_fft=int(sfreq * 2), verbose=False
        )

        for ep_idx in range(len(epochs)):
            stage_code_int = int(epochs.events[ep_idx, 2])
            state_label = INT_TO_STAGE_LABEL.get(stage_code_int, "UNCLASSIFIED")

            band_vals = {
                b: float(np.trapezoid(psd[ep_idx, (freqs >= lo) & (freqs < hi)], freqs[(freqs >= lo) & (freqs < hi)]))
                for b, (lo, hi) in BANDS.items()
            }

            # Inject ~3% corrupted jaw-clench sensor spikes (>500 uV^2) for Quarantine audit demo
            if np.random.rand() < 0.03:
                band_vals["BETA"] = float(np.random.uniform(600.0, 1450.0))

            all_rows.append({
                "RECORD_ID": f"{session_id}-EP{ep_idx:05d}",
                "MEDICAL_RECORD_NUMBER": mrn,
                "PATIENT_FULL_NAME": full_name,
                "PATIENT_EMAIL": email,
                "DATE_OF_BIRTH": dob,
                "CLINIC_CITY": city,
                "WEARABLE_DEVICE": device,
                "SESSION_ID": session_id,
                "EPOCH_MINUTE": ep_idx,
                "DELTA_POWER_UV2": round(band_vals["DELTA"], 3),
                "THETA_POWER_UV2": round(band_vals["THETA"], 3),
                "ALPHA_POWER_UV2": round(band_vals["ALPHA"], 3),
                "BETA_POWER_UV2": round(band_vals["BETA"], 3),
                "GAMMA_POWER_UV2": round(band_vals["GAMMA"], 3),
                "LABELED_STATE": state_label,
            })

    return pd.DataFrame(all_rows)

def load_to_snowflake(df: pd.DataFrame):
    conn = snowflake.connector.connect(
        account="DCUYNDN-HJ87912",
        user="DAKSHU",
        password=os.environ["SNOWFLAKE_PASSWORD"],
        role="ACCOUNTADMIN",
        warehouse="COMPUTE_WH",
        database="NEURO_CAPSTONE_DB",
        schema="BRONZE",
    )
    success, nchunks, nrows, _ = write_pandas(conn, df, "RAW_EEG_EPOCHS", auto_create_table=False)
    print(f"SUCCESS: Loaded {nrows:,} rows into NEURO_CAPSTONE_DB.BRONZE.RAW_EEG_EPOCHS (chunks={nchunks})")
    conn.close()

if __name__ == "__main__":
    df = build_real_human_eeg_dataset(num_subjects=12)
    os.makedirs("raw data", exist_ok=True)
    df.to_csv(os.path.join("raw data", "physionet_human_eeg_bronze.csv"), index=False)
    load_to_snowflake(df)