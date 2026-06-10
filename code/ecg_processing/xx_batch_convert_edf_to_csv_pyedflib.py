"""
Batch convert EDF files to CSV.

Default input root:
C:\\Users\\kobas\\OneDrive\\Desktop\\Meta\\2308_Afterdark\\00_CleanData\\ECG

Output:
A new folder inside the root directory named: CSV_from_EDF

Each EDF is converted to a CSV with the same base filename. If EDF files are in
subfolders, the subfolder structure is preserved in the output folder.

Install dependency first:
    pip install pyedflib pandas numpy

Run:
    python batch_convert_edf_to_csv.py

Optional custom paths:
    python batch_convert_edf_to_csv.py --input-root "C:\\path\\to\\EDF_folder" --output-folder "C:\\path\\to\\output_folder"
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import List, Dict, Any

import numpy as np
import pandas as pd

try:
    import pyedflib
except ImportError as exc:
    raise SystemExit(
        "Missing dependency: pyedflib\n"
        "Install it with:\n"
        "    pip install pyedflib pandas numpy\n"
    ) from exc


DEFAULT_INPUT_ROOT = Path(
    r"C:\Users\kobas\OneDrive\Desktop\Meta\2308_Afterdark\00_CleanData\ECG"
)
DEFAULT_OUTPUT_FOLDER_NAME = "CSV_from_EDF"


def safe_channel_name(label: str, index: int) -> str:
    """Return a clean, non-empty, unique-ish column name base."""
    cleaned = "".join(ch if ch.isalnum() or ch in ("_", "-", ".") else "_" for ch in label.strip())
    return cleaned or f"signal_{index + 1}"


def make_unique_names(names: List[str]) -> List[str]:
    """Ensure channel names are unique for CSV columns."""
    counts: Dict[str, int] = {}
    unique = []
    for name in names:
        if name not in counts:
            counts[name] = 0
            unique.append(name)
        else:
            counts[name] += 1
            unique.append(f"{name}_{counts[name] + 1}")
    return unique


def read_edf_to_dataframe(edf_path: Path) -> tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Read an EDF file into a pandas DataFrame.

    For equal sampling-rate channels, output columns are:
        sample_index, time_s, <channels...>

    For unequal sampling-rate channels, channels are interpolated onto the
    highest sampling-rate time base, and the summary marks resampled=True.
    """
    reader = pyedflib.EdfReader(str(edf_path))
    try:
        n_channels = reader.signals_in_file
        labels_raw = reader.getSignalLabels()
        labels = make_unique_names(
            [safe_channel_name(label, idx) for idx, label in enumerate(labels_raw)]
        )
        sample_freqs = np.array([reader.getSampleFrequency(i) for i in range(n_channels)], dtype=float)
        n_samples_per_channel = np.array(reader.getNSamples(), dtype=int)
        duration_s = float(reader.file_duration)

        if n_channels == 0:
            raise ValueError("EDF contains no signal channels.")

        same_sampling = np.allclose(sample_freqs, sample_freqs[0]) and len(set(n_samples_per_channel)) == 1

        if same_sampling:
            fs = float(sample_freqs[0])
            n_samples = int(n_samples_per_channel[0])
            data = {
                "sample_index": np.arange(n_samples, dtype=np.int64),
                "time_s": np.arange(n_samples, dtype=float) / fs,
            }
            for i, label in enumerate(labels):
                data[label] = reader.readSignal(i)
            df = pd.DataFrame(data)
            resampled = False
            output_fs = fs
        else:
            # Use highest sampling frequency as common grid.
            output_fs = float(np.max(sample_freqs))
            n_samples = int(round(duration_s * output_fs))
            common_time = np.arange(n_samples, dtype=float) / output_fs
            data = {
                "sample_index": np.arange(n_samples, dtype=np.int64),
                "time_s": common_time,
            }
            for i, label in enumerate(labels):
                signal = reader.readSignal(i)
                channel_time = np.arange(len(signal), dtype=float) / float(sample_freqs[i])
                data[label] = np.interp(common_time, channel_time, signal)
            df = pd.DataFrame(data)
            resampled = True

        summary = {
            "edf_file": str(edf_path),
            "channels": n_channels,
            "channel_labels": "; ".join(labels_raw),
            "sample_frequencies_hz": "; ".join(str(x) for x in sample_freqs),
            "samples_per_channel": "; ".join(str(x) for x in n_samples_per_channel),
            "duration_s": duration_s,
            "output_rows": len(df),
            "resampled_to_common_timebase": resampled,
            "output_sample_frequency_hz": output_fs,
        }
        return df, summary
    finally:
        reader.close()


def convert_one_file(edf_path: Path, input_root: Path, output_root: Path) -> Dict[str, Any]:
    relative_path = edf_path.relative_to(input_root)
    output_csv = output_root / relative_path.with_suffix(".csv")
    output_csv.parent.mkdir(parents=True, exist_ok=True)

    df, summary = read_edf_to_dataframe(edf_path)
    df.to_csv(output_csv, index=False)

    summary["csv_file"] = str(output_csv)
    summary["status"] = "ok"
    summary["error"] = ""
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch convert EDF files to CSV.")
    parser.add_argument(
        "--input-root",
        type=Path,
        default=DEFAULT_INPUT_ROOT,
        help="Root folder containing EDF files.",
    )
    parser.add_argument(
        "--output-folder",
        type=Path,
        default=None,
        help="Output folder. Defaults to <input-root>/CSV_from_EDF.",
    )
    parser.add_argument(
        "--overwrite-summary",
        action="store_true",
        help="Overwrite conversion_summary.csv if it already exists.",
    )
    args = parser.parse_args()

    input_root = args.input_root.expanduser().resolve()
    output_root = (
        args.output_folder.expanduser().resolve()
        if args.output_folder is not None
        else input_root / DEFAULT_OUTPUT_FOLDER_NAME
    )

    if not input_root.exists():
        print(f"Input root does not exist: {input_root}", file=sys.stderr)
        return 1

    edf_files = sorted(
        p for p in input_root.rglob("*.edf")
        if output_root not in p.parents
    )

    if not edf_files:
        print(f"No .edf files found under: {input_root}")
        return 0

    output_root.mkdir(parents=True, exist_ok=True)
    summary_path = output_root / "conversion_summary.csv"

    if summary_path.exists() and not args.overwrite_summary:
        print(
            f"Summary file already exists: {summary_path}\n"
            "It will be overwritten at the end. Use --overwrite-summary to suppress this warning."
        )

    print(f"Input root:  {input_root}")
    print(f"Output root: {output_root}")
    print(f"EDF files found: {len(edf_files)}")

    summaries: List[Dict[str, Any]] = []
    for idx, edf_path in enumerate(edf_files, start=1):
        print(f"[{idx}/{len(edf_files)}] Converting: {edf_path.name}")
        try:
            summaries.append(convert_one_file(edf_path, input_root, output_root))
        except Exception as exc:  # Continue batch if one file fails.
            print(f"    ERROR: {exc}", file=sys.stderr)
            summaries.append(
                {
                    "edf_file": str(edf_path),
                    "csv_file": "",
                    "status": "error",
                    "error": repr(exc),
                }
            )

    # Use csv.DictWriter instead of pandas so partially missing fields are handled cleanly.
    all_keys = []
    for item in summaries:
        for key in item.keys():
            if key not in all_keys:
                all_keys.append(key)

    with summary_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=all_keys)
        writer.writeheader()
        writer.writerows(summaries)

    ok_count = sum(1 for s in summaries if s.get("status") == "ok")
    error_count = sum(1 for s in summaries if s.get("status") == "error")

    print("Done.")
    print(f"Converted successfully: {ok_count}")
    print(f"Errors: {error_count}")
    print(f"Summary: {summary_path}")
    return 0 if error_count == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
