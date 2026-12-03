import os
import pandas as pd

root_dir = r"C:\Users\Guest User\Dak\my-first-git-project\neuro-biometric-lakehouse\raw data"

for dirpath, _, filenames in os.walk(root_dir):
    for f in filenames:
        full_path = os.path.join(dirpath, f)
        size_mb = os.path.getsize(full_path) / (1024 * 1024)
        print(f"\nFILE: {full_path} ({size_mb:.2f} MB)")

        if f.lower().endswith(".csv"):
            df = pd.read_csv(full_path, nrows=5)
            total_rows = sum(1 for _ in open(full_path, encoding="utf-8", errors="ignore")) - 1
            print(f"  -> CSV | Rows: ~{total_rows} | Cols ({len(df.columns)}): {list(df.columns[:12])}")
        elif f.lower().endswith((".xlsx", ".xls")):
            xl = pd.ExcelFile(full_path)
            print(f"  -> Excel Sheets: {xl.sheet_names}")
            df = xl.parse(xl.sheet_names[0], nrows=5)
            print(f"  -> Sheet 1 Cols ({len(df.columns)}): {list(df.columns[:12])}")
        elif f.lower().endswith(".txt"):
            with open(full_path, "r", encoding="utf-8", errors="ignore") as txt:
                print(f"  -> TXT Content: {txt.read()[:250].strip()}")