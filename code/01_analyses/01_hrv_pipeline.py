"""
AfterDark Study — Script 03: HRV Pipeline
==========================================
SenseLab, TUM | Kobas B. | 2023-2026

Aligns ABPMpro ECG recordings to the HBT-anchored time axis and computes
baseline-corrected HR and HRV metrics for in-session analyses.

Key operations:
  - Load 5-min windowed HRV features (pre-computed from beat-level RR intervals)
  - Align ECG device time to HBT using calibrated ABPMpro_start_cal timestamps
  - Filter sessions with implausible timing offsets (corrupt timestamps)
  - Quality filter: valid_rr_fraction >= 0.80, n_rr_valid >= 20
  - Compute session-specific baseline (HBT-270 to HBT-240 min — first 30 min
    of the analysis window, identical to the CBT and skin temperature baseline.
    No additional trimming of the window start is applied: participants are
    seated from session start at HBT-330 and fully settled before HBT-270.)
  - Express all HRV outcomes as within-session, within-person delta from baseline

Coverage:
  41 of 60 eligible sessions (15 participants × 4 scenarios) have valid HRV data.
  18 session-files excluded due to implausible ABPMpro_start_cal timestamps
  (erroneous default timestamps for P101, P103-P107, P112-P114, P116).
  ECG recordings cover the in-session period only (not overnight).
  HRV analyses are therefore pre-specified as exploratory.

Missingness check:
  Sessions with and without HRV data do not differ on overnight CBT metrics
  (Mann-Whitney U, all p>0.25; see data/qc/correlation_matrix_data.csv).

Outputs:
  data/analysis_datasets/hrv_insession_5min.csv   — 5-min windows, HBT-aligned
  data/analysis_datasets/hrv_session_metrics.csv  — session-level means
"""

import pandas as pd
import numpy as np
import zipfile
import io
import re
import datetime
from openpyxl import load_workbook
from pathlib import Path

# ── Configuration ──────────────────────────────────────────────────────────────
ECG_ZIP      = 'raw_data/ECG_HR_HRV_features.zip'
SESSION_META_V3 = 'raw_data/00_SessionMeta_v3.csv'
SESSION_META    = 'raw_data/00_SessionMeta.xlsx'
OUT_DIR      = 'data/analysis_datasets/'
EXCL         = [111]

# Analysis window and baseline
ANALYSIS_START = -270   # minutes from HBT — full window matching CBT and skin temp
ANALYSIS_END   =  -90
BASELINE_START = -270   # first 30 min of analysis window (HBT-270 to HBT-240)
BASELINE_END   = -240   # identical to CBT baseline convention

# Valid HBT offset range (minutes from ECG t=0 to HBT)
# Analysis window: HBT-270 to HBT-90 (identical to CBT and skin temperature)
# Baseline: HBT-270 to HBT-240 (first 30 min of window, same as CBT)
HBT_OFFSET_MIN = 240  # minutes
HBT_OFFSET_MAX = 480  # minutes

# Quality filters
MIN_VALID_RR_FRACTION = 0.80
MIN_N_RR_VALID        = 20

Path(OUT_DIR).mkdir(parents=True, exist_ok=True)


def load_session_timing(meta_xlsx, meta_v3_csv):
    """
    Compute HBT offset (seconds from ECG t=0 to HBT) for each session.
    Uses ABPMpro_start_cal from v3 metadata merged onto session info from xlsx.
    Filters to physiologically plausible offsets only.
    """
    # Session times from xlsx (correct source)
    wb = load_workbook(meta_xlsx, read_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    sm_new = pd.DataFrame(rows[1:], columns=rows[0])
    sm_new['participant_id'] = sm_new['Participant'].str.replace('P', '').astype(int)

    def to_local(date_val, time_val):
        if not isinstance(time_val, datetime.time):
            return pd.NaT
        dt = datetime.datetime.combine(date_val.date(), time_val)
        if time_val.hour < 6:
            dt += datetime.timedelta(days=1)
        return pd.Timestamp(dt)

    sm_new['session_end_local'] = sm_new.apply(
        lambda r: to_local(r['Date'], r['End']), axis=1)
    sm_new['hbt_local'] = sm_new['session_end_local'] + pd.Timedelta(minutes=30)
    sm_new = sm_new.sort_values(['participant_id', 'session_end_local'])
    sm_new['sess_letter'] = sm_new.groupby('participant_id').cumcount().apply(
        lambda i: chr(ord('a') + i))

    # ABPMpro start times from v3 csv
    sm_v3 = pd.read_csv(meta_v3_csv)
    sm_v3['participant_id'] = sm_v3['participant'].str.replace('P', '').astype(int)
    sm_v3['abpm_start'] = pd.to_datetime(
        sm_v3['ABPMpro_start_cal'], format='mixed', dayfirst=True, errors='coerce')
    sm_v3['sess_letter'] = sm_v3['session'].apply(lambda s: chr(ord('a') + int(s) - 1))

    merged = sm_new.merge(
        sm_v3[['participant_id', 'sess_letter', 'abpm_start']],
        on=['participant_id', 'sess_letter'], how='left')

    merged['hbt_offset_s'] = (
        merged['hbt_local'] - merged['abpm_start']).dt.total_seconds()

    # Filter plausible offsets
    merged['timing_valid'] = merged['hbt_offset_s'].between(
        HBT_OFFSET_MIN * 60, HBT_OFFSET_MAX * 60)

    return merged[['participant_id', 'sess_letter', 'Scenario',
                   'hbt_offset_s', 'timing_valid']].rename(
                       columns={'Scenario': 'scenario'})


def load_hrv_windows(zip_path, timing_df, participants_df, cbt_df):
    """Load and align all HRV 5-min window files."""
    sex_map = dict(zip(participants_df['participant_id'],
                       participants_df['sex'].map({'M': 1, 'F': 0})))
    so_map  = (cbt_df.groupby(['participant_id', 'scenario'])['session_order']
               .first().reset_index())

    all_hrv = []
    with zipfile.ZipFile(zip_path) as z:
        hrv_files = sorted([n for n in z.namelist()
                            if 'window_features_5min' in n and n.endswith('.csv')])

        for f in hrv_files:
            base = f.split('/')[-1]
            m = re.match(r'(\d{3})([a-d])', base)
            if not m:
                continue
            pid, sess_letter = int(m.group(1)), m.group(2)
            if pid in EXCL:
                continue

            meta = timing_df[(timing_df['participant_id'] == pid) &
                             (timing_df['sess_letter'] == sess_letter) &
                             (timing_df['timing_valid'] == True)]
            if len(meta) == 0:
                continue
            meta = meta.iloc[0]

            content = z.read(f)
            df = pd.read_csv(io.BytesIO(content))
            if len(df) == 0:
                continue

            df['participant_id']  = pid
            df['sess_letter']     = sess_letter
            df['scenario']        = int(meta['scenario'])
            df['minutes_from_HBT'] = (df['window_mid_s'] - meta['hbt_offset_s']) / 60

            all_hrv.append(df)

    if not all_hrv:
        print("ERROR: No HRV sessions loaded.")
        return pd.DataFrame()

    hrv = pd.concat(all_hrv, ignore_index=True)

    # Merge session order and sex
    hrv = hrv.merge(so_map, on=['participant_id', 'scenario'], how='left')
    hrv['sex_bin']         = hrv['participant_id'].map(sex_map)
    hrv['session_order_c'] = hrv['session_order'] - 2.5
    hrv['scen_10']  = (hrv['scenario'] == 10).astype(int)
    hrv['scen_100'] = (hrv['scenario'] == 100).astype(int)
    hrv['scen_1k']  = (hrv['scenario'] == 1000).astype(int)

    return hrv


def apply_quality_filter(hrv):
    """Remove windows failing RR quality criteria."""
    n_before = len(hrv)
    hrv = hrv[(hrv['valid_rr_fraction'] >= MIN_VALID_RR_FRACTION) &
              (hrv['n_rr_valid'] >= MIN_N_RR_VALID)].copy()
    print(f"  Quality filter: {n_before} → {len(hrv)} windows")
    return hrv


def compute_baseline_corrections(hrv_win):
    """Compute session-specific baselines and subtract from all windows."""
    baseline = (hrv_win[hrv_win['minutes_from_HBT'].between(BASELINE_START, BASELINE_END)]
                .groupby(['participant_id', 'scenario'])
                .agg(base_hr=('mean_hr_bpm', 'mean'),
                     base_rmssd=('rmssd_ms', 'mean'),
                     base_sdnn=('sdnn_ms', 'mean'))
                .reset_index())

    hrv_win = hrv_win.merge(baseline, on=['participant_id', 'scenario'], how='left')
    hrv_win['delta_hr']    = hrv_win['mean_hr_bpm'] - hrv_win['base_hr']
    hrv_win['delta_rmssd'] = hrv_win['rmssd_ms']    - hrv_win['base_rmssd']
    hrv_win['delta_sdnn']  = hrv_win['sdnn_ms']     - hrv_win['base_sdnn']
    return hrv_win


def main():
    print("Loading session timing metadata...")
    participants = pd.read_csv('data/analysis_datasets/participants.csv')
    cbt = pd.read_csv('data/raw_processed/insession_cbt_1min.csv')
    timing = load_session_timing(SESSION_META, SESSION_META_V3)
    valid = timing['timing_valid'].sum()
    invalid = (~timing['timing_valid']).sum()
    print(f"  Valid sessions: {valid}, Invalid (excluded): {invalid}")

    print("\nLoading HRV window files...")
    hrv_all = load_hrv_windows(ECG_ZIP, timing, participants, cbt)
    if len(hrv_all) == 0:
        return
    print(f"  Loaded: {len(hrv_all)} total windows, "
          f"{hrv_all['participant_id'].nunique()} participants")

    print("\nApplying quality filter...")
    hrv_all = apply_quality_filter(hrv_all)

    print("\nExtracting in-session analysis window...")
    hrv_win = hrv_all[hrv_all['minutes_from_HBT'].between(
        ANALYSIS_START, ANALYSIS_END)].copy()
    print(f"  In-session window: {len(hrv_win)} windows")
    print(f"  Sessions: {hrv_win.groupby(['participant_id', 'scenario']).ngroups}")

    print("\nComputing baseline corrections...")
    hrv_win = compute_baseline_corrections(hrv_win)

    hrv_win.to_csv(f'{OUT_DIR}hrv_insession_5min.csv', index=False)
    print(f"\nSaved hrv_insession_5min.csv: {hrv_win.shape}")

    # Session-level summary
    sess = (hrv_win.groupby(['participant_id', 'scenario', 'session_order_c',
                              'sex_bin', 'scen_10', 'scen_100', 'scen_1k'])
            .agg(mean_hr=('mean_hr_bpm', 'mean'),
                 mean_rmssd=('rmssd_ms', 'mean'),
                 mean_sdnn=('sdnn_ms', 'mean'),
                 mean_rr=('mean_rr_ms', 'mean'),
                 n_windows=('rmssd_ms', 'count'))
            .reset_index())
    sess = sess[sess['n_windows'] >= 6]

    sess.to_csv(f'{OUT_DIR}hrv_session_metrics.csv', index=False)
    print(f"Saved hrv_session_metrics.csv: {sess.shape}")

    print("\nSession-level means by scenario:")
    for sc in [1, 10, 100, 1000]:
        sub = sess[sess['scenario'] == sc]
        print(f"  {sc}lx: HR={sub['mean_hr'].mean():.1f}±{sub['mean_hr'].std():.1f}  "
              f"RMSSD={sub['mean_rmssd'].mean():.1f}±{sub['mean_rmssd'].std():.1f}  "
              f"n={len(sub)}")

    print("\nDone.")


if __name__ == '__main__':
    main()
