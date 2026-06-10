from pathlib import Path
import sys
import csv
import traceback

import numpy as np
import pandas as pd
import edfio


ROOT = Path(r"C:\Users\kobas\OneDrive\Desktop\Meta\2308_Afterdark\00_CleanData\ECG")
OUT_ROOT = ROOT / "CSV_from_EDF"

# Avoid re-processing files inside the output folder
edf_files = [
    p for p in ROOT.rglob("*.edf")
    if OUT_ROOT not in p.parents
]

OUT_ROOT.mkdir(exist_ok=True)

summary_rows = []

if not edf_files:
    print(f"No EDF files found under: {ROOT}")
    sys.exit(0)

print(f"Found {len(edf_files)} EDF file(s).")
print(f"Writing CSVs to: {OUT_ROOT}")

for edf_path in edf_files:
    rel = edf_path.relative_to(ROOT)
    out_dir = OUT_ROOT / rel.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    out_csv = out_dir / f"{edf_path.stem}.csv"

    print(f"\nConverting: {rel}")

    try:
        edf = edfio.read_edf(edf_path)

        signals = edf.signals
        labels = [s.label.strip() or f"signal_{i+1}" for i, s in enumerate(signals)]
        freqs = [float(s.sampling_frequency) for s in signals]

        # This script assumes all channels have the same sampling frequency.
        # That is true for your earlier ECG EDF files.
        if len(set(freqs)) != 1:
            raise ValueError(
                f"Signals have different sampling frequencies: {dict(zip(labels, freqs))}. "
                "This simple wide CSV export expects equal sampling rates."
            )

        fs = freqs[0]
        data = [np.asarray(s.data, dtype=float) for s in signals]

        min_len = min(len(x) for x in data)
        if len(set(len(x) for x in data)) != 1:
            print("Warning: channel lengths differ; truncating to shortest channel.")

        data = [x[:min_len] for x in data]

        df = pd.DataFrame({
            "sample_index": np.arange(min_len, dtype=np.int64),
            "time_s": np.arange(min_len, dtype=float) / fs,
        })

        for label, values in zip(labels, data):
            clean_label = label.replace(" ", "_")
            df[clean_label] = values

        df.to_csv(out_csv, index=False)

        duration_s = min_len / fs

        summary_rows.append({
            "edf_file": str(edf_path),
            "csv_file": str(out_csv),
            "status": "ok",
            "n_signals": len(signals),
            "signal_labels": "; ".join(labels),
            "sampling_frequencies_hz": "; ".join(str(f) for f in freqs),
            "n_samples": min_len,
            "duration_s": duration_s,
            "error": "",
        })

        print(f"Saved: {out_csv}")
        print(f"Samples: {min_len:,}; duration: {duration_s/3600:.2f} h; fs: {fs} Hz")

    except Exception as e:
        print(f"FAILED: {rel}")
        print(e)

        summary_rows.append({
            "edf_file": str(edf_path),
            "csv_file": str(out_csv),
            "status": "failed",
            "n_signals": "",
            "signal_labels": "",
            "sampling_frequencies_hz": "",
            "n_samples": "",
            "duration_s": "",
            "error": traceback.format_exc(),
        })

summary_csv = OUT_ROOT / "conversion_summary.csv"

with open(summary_csv, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "edf_file",
            "csv_file",
            "status",
            "n_signals",
            "signal_labels",
            "sampling_frequencies_hz",
            "n_samples",
            "duration_s",
            "error",
        ],
    )
    writer.writeheader()
    writer.writerows(summary_rows)

print(f"\nDone. Summary written to: {summary_csv}")