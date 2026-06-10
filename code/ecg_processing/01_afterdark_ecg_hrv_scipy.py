"""
AfterDark ECG -> HR / HRV feature extraction (SciPy version)
=============================================================

Purpose
-------
Processes ABPMPro EDF-to-CSV ECG exports with columns such as:
    sample_index, time_s, ECG_I, ECG_II, ECG_III

Outputs:
    ECG_HR_HRV_features/
        beat_level_rr_hr/<file>_beats.csv
        window_features_1min/<file>_hr_1min.csv
        window_features_5min/<file>_hrv_5min.csv
        processing_summary.csv

Dependencies:
    pip install pandas numpy scipy

Notes
-----
- This is the dependency-light version using scipy.signal rather than neurokit2.
- It chooses the best ECG channel automatically.
- It estimates sampling rate from time_s; for your ABPMPro raw ECG this should resolve to ~256 Hz.
- 5-min windows are intended for HRV; 1-min windows are mainly for HR trends.
"""

from __future__ import annotations

from pathlib import Path
import traceback
import numpy as np
import pandas as pd
from scipy import signal


# ---------------------------------------------------------------------
# User settings
# ---------------------------------------------------------------------
ECG_ROOT = Path(r"C:\Users\kobas\OneDrive\Desktop\Meta\2308_Afterdark\00_CleanData\ECG")
DEFAULT_CSV_ROOT = ECG_ROOT / "CSV_from_EDF"
CSV_ROOT = DEFAULT_CSV_ROOT if DEFAULT_CSV_ROOT.exists() else Path.cwd()
OUT_ROOT = ECG_ROOT / "ECG_HR_HRV_features" if DEFAULT_CSV_ROOT.exists() else CSV_ROOT.parent / "ECG_HR_HRV_features"

BEAT_OUT = OUT_ROOT / "beat_level_rr_hr"
WIN1_OUT = OUT_ROOT / "window_features_1min"
WIN5_OUT = OUT_ROOT / "window_features_5min"
for d in [OUT_ROOT, BEAT_OUT, WIN1_OUT, WIN5_OUT]:
    d.mkdir(parents=True, exist_ok=True)

MIN_RR_S = 0.30       # 200 bpm upper plausible HR limit
MAX_RR_S = 2.00       # 30 bpm lower plausible HR limit
SAMPLE_ROWS_FOR_CHANNEL_SELECTION = 200_000
WINDOWS = {60: "1min", 300: "5min"}


def find_csv_files(root: Path) -> list[Path]:
    files = []
    for p in root.rglob("*.csv"):
        name = p.name.lower()
        if any(k in name for k in ["conversion_summary", "processing_summary", "_beats", "_hrv_", "_hr_"]):
            continue
        if OUT_ROOT in p.parents:
            continue
        files.append(p)
    return sorted(files)


def get_ecg_columns(csv_path: Path) -> list[str]:
    header = pd.read_csv(csv_path, nrows=0).columns.tolist()
    ecg_cols = [c for c in header if c.upper().startswith("ECG")]
    if not ecg_cols:
        ecg_cols = [c for c in header if c not in ["sample_index", "time_s", "Time", "time"]]
    return ecg_cols


def estimate_sampling_rate(time_s: np.ndarray) -> float:
    dt = np.diff(time_s[: min(len(time_s), 200_000)])
    dt = dt[np.isfinite(dt) & (dt > 0)]
    if len(dt) == 0:
        raise ValueError("Could not estimate sampling rate from time_s.")
    return float(round(1.0 / np.median(dt), 6))


def choose_best_ecg_channel(csv_path: Path, ecg_cols: list[str]) -> tuple[str, dict]:
    header = pd.read_csv(csv_path, nrows=0).columns.tolist()
    usecols = (["time_s"] if "time_s" in header else []) + ecg_cols
    sample = pd.read_csv(csv_path, usecols=usecols, nrows=SAMPLE_ROWS_FOR_CHANNEL_SELECTION)
    scores = {}
    for col in ecg_cols:
        x = pd.to_numeric(sample[col], errors="coerce").to_numpy(float)
        x = x[np.isfinite(x)]
        if len(x) < 1000:
            scores[col] = -np.inf
            continue
        std = np.nanstd(x)
        p2p = np.nanpercentile(x, 99) - np.nanpercentile(x, 1)
        unique_fraction = len(np.unique(x[: min(len(x), 50_000)])) / min(len(x), 50_000)
        if std <= 1e-9 or p2p <= 1e-9:
            score = -np.inf
        else:
            score = np.log1p(std) + np.log1p(p2p) + 2.0 * unique_fraction
        scores[col] = float(score)
    best = max(scores, key=scores.get)
    if not np.isfinite(scores[best]):
        raise ValueError(f"No usable ECG channel found. Channel scores: {scores}")
    return best, scores


def bandpass_filter_ecg(x: np.ndarray, fs: float) -> np.ndarray:
    low = 5.0
    high = min(20.0, fs * 0.45)
    sos = signal.butter(3, [low, high], btype="bandpass", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, x)


def detect_r_peaks(ecg: np.ndarray, fs: float) -> tuple[np.ndarray, float]:
    x = np.asarray(ecg, dtype=float)
    x = x - np.nanmedian(x)
    bad = ~np.isfinite(x)
    if bad.any():
        good = ~bad
        if good.sum() < fs * 10:
            raise ValueError("Too little finite ECG data.")
        x[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(good), x[good])
    xf = bandpass_filter_ecg(x, fs)

    candidates = []
    for polarity in [1.0, -1.0]:
        y = polarity * xf
        noise = np.nanmedian(np.abs(y - np.nanmedian(y))) / 0.6745
        if not np.isfinite(noise) or noise <= 0:
            noise = np.nanstd(y)
        height = np.nanmedian(y) + 2.5 * noise
        min_distance = int(round(MIN_RR_S * fs))
        peaks, props = signal.find_peaks(
            y,
            height=height,
            distance=min_distance,
            prominence=max(noise * 1.5, 1e-9),
        )
        med_prom = float(np.nanmedian(props.get("prominences", np.array([0.0])))) if len(peaks) else 0.0
        candidates.append((peaks, med_prom, polarity))

    peaks, _, polarity = max(candidates, key=lambda z: (len(z[0]), z[1]))
    if len(peaks) < 5:
        raise ValueError("Too few R peaks detected.")
    return peaks, polarity


def make_beats_dataframe(time_s: np.ndarray, peaks: np.ndarray) -> pd.DataFrame:
    peak_times = time_s[peaks]
    rr_s = np.diff(peak_times)
    beat_time = peak_times[1:]
    hr_bpm = 60.0 / rr_s
    valid_rr = (
        np.isfinite(rr_s)
        & (rr_s >= MIN_RR_S)
        & (rr_s <= MAX_RR_S)
        & (hr_bpm >= 30)
        & (hr_bpm <= 200)
    )
    return pd.DataFrame(
        {
            "beat_time_s": beat_time,
            "rr_s": rr_s,
            "rr_ms": rr_s * 1000.0,
            "hr_bpm": hr_bpm,
            "valid_rr": valid_rr,
        }
    )


def window_features(beats: pd.DataFrame, window_s: int) -> pd.DataFrame:
    if beats.empty:
        return pd.DataFrame()
    max_t = float(np.nanmax(beats["beat_time_s"]))
    starts = np.arange(0, max_t + 1e-9, window_s)
    rows = []
    for start in starts:
        end = start + window_s
        w = beats[(beats["beat_time_s"] >= start) & (beats["beat_time_s"] < end)]
        wv = w[w["valid_rr"]].copy()
        n_total = len(w)
        n_valid = len(wv)
        rr_ms = wv["rr_ms"].to_numpy(float)
        hr = wv["hr_bpm"].to_numpy(float)
        if n_valid >= 3:
            diff = np.diff(rr_ms)
            rmssd_ms = float(np.sqrt(np.mean(diff**2))) if len(diff) else np.nan
            sdnn_ms = float(np.std(rr_ms, ddof=1)) if len(rr_ms) > 1 else np.nan
            mean_hr = float(np.mean(hr))
            median_hr = float(np.median(hr))
            mean_rr_ms = float(np.mean(rr_ms))
        else:
            rmssd_ms = sdnn_ms = mean_hr = median_hr = mean_rr_ms = np.nan
        rows.append(
            {
                "window_start_s": float(start),
                "window_end_s": float(end),
                "window_mid_s": float(start + window_s / 2),
                "window_s": int(window_s),
                "n_rr_total": int(n_total),
                "n_rr_valid": int(n_valid),
                "valid_rr_fraction": n_valid / n_total if n_total else np.nan,
                "quality_ok": bool(n_valid >= (180 if window_s >= 300 else 20) and (n_valid / n_total if n_total else 0) >= 0.80),
                "mean_hr_bpm": mean_hr,
                "median_hr_bpm": median_hr,
                "mean_rr_ms": mean_rr_ms,
                "sdnn_ms": sdnn_ms,
                "rmssd_ms": rmssd_ms,
            }
        )
    return pd.DataFrame(rows)


def process_file(csv_path: Path) -> dict:
    result = {"file": str(csv_path), "status": "started"}
    ecg_cols = get_ecg_columns(csv_path)
    if "time_s" not in pd.read_csv(csv_path, nrows=0).columns:
        raise ValueError("Expected a time_s column.")
    best_col, scores = choose_best_ecg_channel(csv_path, ecg_cols)
    df = pd.read_csv(csv_path, usecols=["time_s", best_col])
    time_s = pd.to_numeric(df["time_s"], errors="coerce").to_numpy(float)
    ecg = pd.to_numeric(df[best_col], errors="coerce").to_numpy(float)
    fs = estimate_sampling_rate(time_s)
    peaks, polarity = detect_r_peaks(ecg, fs)
    beats = make_beats_dataframe(time_s, peaks)

    stem = csv_path.stem
    beats.to_csv(BEAT_OUT / f"{stem}_beats.csv", index=False)
    win1 = window_features(beats, 60)
    win5 = window_features(beats, 300)
    win1.to_csv(WIN1_OUT / f"{stem}_hr_1min.csv", index=False)
    win5.to_csv(WIN5_OUT / f"{stem}_hrv_5min.csv", index=False)

    result.update(
        {
            "status": "ok",
            "best_channel": best_col,
            "sampling_rate_hz": fs,
            "polarity": polarity,
            "n_samples": len(df),
            "n_rpeaks": len(peaks),
            "duration_h": (time_s[-1] - time_s[0]) / 3600 if len(time_s) > 1 else np.nan,
            "channel_scores": repr(scores),
        }
    )
    return result


def main() -> None:
    files = find_csv_files(CSV_ROOT)
    print(f"Found {len(files)} ECG CSV files under {CSV_ROOT}")
    rows = []
    for i, f in enumerate(files, start=1):
        print(f"[{i}/{len(files)}] {f.name}")
        try:
            rows.append(process_file(f))
        except Exception as exc:
            rows.append({"file": str(f), "status": "failed", "error": str(exc), "traceback": traceback.format_exc()})
            print(f"  FAILED: {exc}")
    pd.DataFrame(rows).to_csv(OUT_ROOT / "processing_summary.csv", index=False)
    print(f"Saved outputs to {OUT_ROOT}")


if __name__ == "__main__":
    main()
