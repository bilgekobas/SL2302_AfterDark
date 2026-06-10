"""
AfterDark Study — Script 04: Overnight CBT Metrics
====================================================
SenseLab, TUM | Kobas B. | 2023-2026

Computes per-session overnight CBT summary metrics from the master CBT dataset.

Analysis window: HBT+90 to HBT+450 min (6 hours).
Baseline: window-start (HBT+90 to HBT+120 min) — confirmed primary baseline.
Excludes post_wake segment rows (rising CBT after wake contaminates metrics).

Session exclusions (pre-specified, physiological grounds):
  P106 all 4:   early_wake_in_window
  P103 1lx/10lx: late_sleep_onset
  P102 10lx/100lx: nadir_before_window
  P107 10lx:    short_overnight_coverage
  (9 sessions total excluded; 42 retained)

Metrics computed:
  nadir_cbt:           absolute CBT minimum in window
  nadir_delta_ws:      nadir depth from window-start baseline
  nadir_time_min:      timing of nadir (min from HBT)
  slope_to_nadir_ws:   linear slope from window start to nadir (°C/h)
  cooling_onset_min:   first sustained 15-min declining period
  auc_ws:              area under ΔCBT curve (window-start baseline)

Outputs:
  data/analysis_datasets/overnight_metrics.csv
"""

import pandas as pd
import numpy as np
from scipy import stats as scipy_stats
from scipy.signal import savgol_filter
from scipy.integrate import trapezoid
from pathlib import Path

# ── Configuration ──────────────────────────────────────────────────────────────
CBT_MASTER   = 'data/raw_processed/cbt_master.csv'
MEL_METRICS  = 'data/analysis_datasets/melatonin_session_metrics.csv'
PARTICIPANTS = 'data/analysis_datasets/participants.csv'
OUT_DIR      = 'data/analysis_datasets/'
EXCL         = [111]   # excluded from primary analyses

# Analysis window
OV_START = 90    # minutes from HBT
OV_END   = 450

# Window-start baseline
BASE_START = 90
BASE_END   = 120

# Excluded sessions (overnight_concern != 'none' → excluded from analyses)
EXCLUDED_OVERNIGHT = [
    (106, 1), (106, 10), (106, 100), (106, 1000),  # early_wake_in_window
    (103, 1), (103, 10),                             # late_sleep_onset
    (102, 10), (102, 100),                           # nadir_before_window
    (107, 10),                                       # short_overnight_coverage
]

Path(OUT_DIR).mkdir(parents=True, exist_ok=True)


def compute_cooling_onset(cbt_vals, t_vals, min_sustained_min=15, deriv_threshold=-0.002):
    """
    Find the first sustained declining period.
    Returns timing (min from HBT) or NaN if not detected.
    """
    if len(cbt_vals) < 31:
        return np.nan
    wl = min(31, len(cbt_vals) if len(cbt_vals) % 2 == 1 else len(cbt_vals) - 1)
    smoothed = savgol_filter(cbt_vals, wl, 2)
    deriv    = np.gradient(smoothed, t_vals)
    steps    = min_sustained_min  # ~1 per minute
    for i in range(len(deriv) - steps):
        if all(deriv[i:i + steps] < deriv_threshold):
            return float(t_vals[i])
    return np.nan


def main():
    print("Loading CBT master dataset...")
    master = pd.read_csv(CBT_MASTER)
    pt     = pd.read_csv(PARTICIPANTS)
    mel    = pd.read_csv(MEL_METRICS)

    sex_map = dict(zip(pt['participant_id'], pt['sex'].map({'M': 1, 'F': 0})))
    master['sex_bin'] = master['participant_id'].map(sex_map)

    # Exclude primary analysis exclusions
    master = master[~master['participant_id'].isin(EXCL)]

    # Overnight window, valid CBT, no post_wake
    ov = master[(master['cbt_valid'] == 1) &
                (master['minutes_from_HBT'].between(OV_START, OV_END)) &
                (master['segment'].isin(['transit', 'sleep', 'post_wake']))].copy()

    # Window-start baseline
    base_ws = (ov[ov['minutes_from_HBT'].between(BASE_START, BASE_END)]
               .groupby(['participant_id', 'scenario'])['cbt']
               .mean().reset_index(name='base_ws'))
    ov = ov.merge(base_ws, on=['participant_id', 'scenario'], how='left')
    ov['delta_ws'] = ov['cbt'] - ov['base_ws']

    # Exclude flagged sessions
    excl_set = set(EXCLUDED_OVERNIGHT)
    ov = ov[~ov.apply(lambda r: (r['participant_id'], r['scenario']) in excl_set, axis=1)]
    # Also exclude post_wake rows from analysis
    ov = ov[ov['segment'] != 'post_wake']

    print(f"Overnight analysis: {ov.groupby(['participant_id', 'scenario']).ngroups} sessions")

    # Compute metrics per session
    metrics_rows = []
    for (pid, scen), grp in ov.groupby(['participant_id', 'scenario']):
        grp = grp.sort_values('minutes_from_HBT').reset_index(drop=True)
        if len(grp) < 30:
            continue

        cbt = grp['cbt'].values
        t   = grp['minutes_from_HBT'].values
        so  = grp['session_order_c'].iloc[0] if 'session_order_c' in grp.columns else (
            grp['session_order'].iloc[0] - 2.5)
        sex = grp['sex_bin'].iloc[0]

        ix       = int(np.argmin(cbt))
        nadir_t  = float(t[ix])
        nadir_cbt = float(cbt[ix])

        # Slope to nadir
        slope_ws = np.nan
        if ix >= 10:
            slope_ws = float(scipy_stats.linregress(t[:ix + 1] / 60, cbt[:ix + 1])[0])

        # Cooling onset
        onset = compute_cooling_onset(cbt, t)

        # AUC
        try:
            auc_ws = -float(trapezoid(grp['delta_ws'].values, t / 60))
        except Exception:
            auc_ws = np.nan

        metrics_rows.append({
            'participant_id':    pid,
            'scenario':          scen,
            'session_order_c':   so,
            'sex_bin':           sex,
            'scen_10':           int(scen == 10),
            'scen_100':          int(scen == 100),
            'scen_1k':           int(scen == 1000),
            'nadir_cbt':         nadir_cbt,
            'nadir_delta_ws':    float(grp['delta_ws'].iloc[ix]) if pd.notna(
                grp['delta_ws'].iloc[ix]) else np.nan,
            'nadir_time_min':    nadir_t,
            'slope_to_nadir_ws': slope_ws,
            'cooling_onset_min': onset,
            'auc_ws':            auc_ws,
        })

    ov_met = pd.DataFrame(metrics_rows)

    # Merge melatonin
    mel_prim = mel[~mel['participant_id'].isin(EXCL)][[
        'participant_id', 'scenario', 'mel_late_mean',
        'mel_suppression_pct', 'log_mel_late_c']].copy()
    ov_met = ov_met.merge(mel_prim, on=['participant_id', 'scenario'], how='left')

    ov_met.to_csv(f'{OUT_DIR}overnight_metrics.csv', index=False)
    print(f"Saved overnight_metrics.csv: {ov_met.shape}")

    print("\nMetrics by scenario:")
    for col in ['slope_to_nadir_ws', 'nadir_delta_ws', 'cooling_onset_min']:
        print(f"\n  {col}:")
        for sc in [1, 10, 100, 1000]:
            sub = ov_met[ov_met['scenario'] == sc][col].dropna()
            print(f"    {sc}lx: {sub.mean():.3f} ± {sub.std():.3f}  (n={len(sub)})")

    print("\nDone.")


if __name__ == '__main__':
    main()
