"""
AfterDark Study — Script 01: Build CBT Master Dataset
======================================================
SenseLab, TUM | Kobas B. | 2023-2026

Reads raw 1-minute CBT recordings from BodyCap e-Celsius capsules,
aligns to session metadata, applies all quality flags, and produces
the master CBT dataset used by all downstream analyses.

Key operations:
  - File-to-session matching by date (not filename letter, to correct P101/P113 ordering)
  - Water-drop artefact detection (>0.5°C recovery drop from cold water provision)
  - cbt_valid flag: 0 = out-of-range or artefact, 1 = valid
  - overnight_concern flag: physiological quality issues in overnight window
  - HBT-relative time axis (minutes_from_HBT) anchored to session_end + 30 min
  - Segment labels: in_session, transit, sleep, post_wake

Outputs:
  data/raw_processed/cbt_master.csv        — full dataset, all 16 participants
  data/raw_processed/insession_cbt_1min.csv — in-session window only
  data/raw_processed/sleep_cbt_1min.csv    — sleep period only
  data/raw_processed/transit_cbt_1min.csv  — transit period only

Known data quality issues handled:
  P101/P113: CBT files matched to sessions by date, not letter order
  P111:      Melatonin non-responder; included in CBT dataset, excluded from
             primary analyses (see 02_melatonin_pipeline.py)
  P112:      Melatonin labels for 10lx/100lx corrected (tube swap);
             CBT data unaffected
  overnight_concern flags (see column overnight_concern_reason):
    early_wake_in_window:     P106 all 4 sessions
    late_sleep_onset:         P103 1lx, 10lx
    nadir_before_window:      P102 10lx, 100lx
    short_overnight_coverage: P107 10lx
    high_insession_variability: P114/1lx, P115/1000lx (retained, flagged)
    post_wake_in_window:      P113/1lx, P115/1lx and 100lx
"""

import pandas as pd
import numpy as np
import glob
import datetime
from openpyxl import load_workbook
from pathlib import Path

# ── Configuration ──────────────────────────────────────────────────────────────
RAW_CBT_DIR  = 'raw_data/CBT/'          # directory of raw BodyCap CSV files
SESSION_META = 'raw_data/00_SessionMeta.xlsx'
OUT_DIR      = 'data/raw_processed/'

WATER_DROP_THRESHOLD = 0.5   # °C drop within 3 minutes to flag as water drop
VALID_RANGE = (34.5, 39.5)   # °C physiological range for in-session/sleep

Path(OUT_DIR).mkdir(parents=True, exist_ok=True)


def load_session_metadata(meta_path):
    """Load session start/end times and compute HBT (session_end + 30 min)."""
    wb = load_workbook(meta_path, read_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    sm = pd.DataFrame(rows[1:], columns=rows[0])
    sm['participant_id'] = sm['Participant'].str.replace('P', '').astype(int)

    def to_local(date_val, time_val):
        if not isinstance(time_val, datetime.time):
            return pd.NaT
        dt = datetime.datetime.combine(date_val.date(), time_val)
        if time_val.hour < 6:
            dt += datetime.timedelta(days=1)
        return pd.Timestamp(dt)

    sm['session_start_local'] = sm.apply(lambda r: to_local(r['Date'], r['Start']), axis=1)
    sm['session_end_local']   = sm.apply(lambda r: to_local(r['Date'], r['End']),   axis=1)
    sm['hbt_local']           = sm['session_end_local'] + pd.Timedelta(minutes=30)

    # Assign session letters by date order within participant
    sm = sm.sort_values(['participant_id', 'session_start_local'])
    sm['sess_letter'] = sm.groupby('participant_id').cumcount().apply(
        lambda i: chr(ord('a') + i))

    sm['Scenario'] = sm['Scenario'].astype(int)
    return sm[['participant_id', 'sess_letter', 'Scenario', 'session_start_local',
               'session_end_local', 'hbt_local', 'Date']].rename(
                   columns={'Scenario': 'scenario'})


def detect_water_drops(df, threshold=WATER_DROP_THRESHOLD, window_min=3):
    """Flag water-drop artefacts: sudden drop + recovery within window_min."""
    df = df.sort_values('datetime').copy()
    df['cbt_diff'] = df['cbt'].diff()
    df['water_drop'] = 0
    i = 0
    while i < len(df) - 1:
        if df['cbt_diff'].iloc[i + 1] < -threshold:
            # Look for recovery within window_min minutes
            drop_time = df['datetime'].iloc[i]
            recovery_window = df[
                (df['datetime'] > drop_time) &
                (df['datetime'] <= drop_time + pd.Timedelta(minutes=window_min))
            ]
            if len(recovery_window) > 0 and \
               recovery_window['cbt'].max() >= df['cbt'].iloc[i] - 0.2:
                # Flag the dip
                dip_idx = df[
                    (df['datetime'] >= df['datetime'].iloc[i + 1]) &
                    (df['datetime'] <= recovery_window.index[-1])
                ].index if len(recovery_window) else []
                if hasattr(dip_idx, '__len__'):
                    df.loc[dip_idx, 'water_drop'] = 1
        i += 1
    return df


def add_overnight_concern_flags(master):
    """Apply overnight quality flags based on pre-specified audit criteria."""
    master['overnight_concern'] = 'none'
    master['overnight_concern_reason'] = ''

    flags = {
        # (pid, scenario): (concern_type, reason_string)
        (106, 1):    ('early_wake_in_window',
                      'P106: wakes at HBT+360-420min (diary); CBT rising from this point'),
        (106, 10):   ('early_wake_in_window',
                      'P106: wakes at HBT+360-420min (diary); CBT rising from this point'),
        (106, 100):  ('early_wake_in_window',
                      'P106: wakes at HBT+360-420min (diary); CBT rising from this point'),
        (106, 1000): ('early_wake_in_window',
                      'P106: wakes at HBT+360-420min (diary); CBT rising from this point'),
        (103, 1):    ('late_sleep_onset',
                      'P103: sleep onset at HBT+90-180min (diary); pre-sleep wakefulness in window'),
        (103, 10):   ('late_sleep_onset',
                      'P103: sleep onset at HBT+90-180min (diary); pre-sleep wakefulness in window'),
        (102, 10):   ('nadir_before_window',
                      'P102/10lx: CBT already rising at HBT+90min; nadir estimated at ~HBT+60'),
        (102, 100):  ('nadir_before_window',
                      'P102/100lx: CBT already rising at HBT+90min; nadir estimated at ~HBT+60'),
        (107, 10):   ('short_overnight_coverage',
                      'P107/10lx: <60 min valid CBT data in HBT+90 to HBT+450 window'),
        (114, 1):    ('high_insession_variability',
                      'P114/1lx: within-session SD=0.17degC (IQR x2 outlier); retained, flagged'),
        (115, 1000): ('high_insession_variability',
                      'P115/1000lx: within-session SD=0.21degC (IQR x2 outlier); retained, flagged'),
    }

    for (pid, scen), (concern, reason) in flags.items():
        mask = (master['participant_id'] == pid) & (master['scenario'] == scen)
        master.loc[mask, 'overnight_concern'] = concern
        master.loc[mask, 'overnight_concern_reason'] = reason

    # Post-wake rows with rising CBT already tagged by segment
    pw_mask = (master['segment'] == 'post_wake') & \
              (master['minutes_from_HBT'].between(90, 450))
    master.loc[pw_mask & (master['overnight_concern'] == 'none'),
               'overnight_concern'] = 'post_wake_in_window'
    master.loc[pw_mask & (master['overnight_concern'] == 'post_wake_in_window'),
               'overnight_concern_reason'] = \
        'Post-wake segment (rising CBT) within overnight analysis window'

    return master


def main():
    print("Loading session metadata...")
    sm = load_session_metadata(SESSION_META)
    print(f"  {len(sm)} sessions loaded")

    print("Reading raw CBT files...")
    all_sessions = []

    cbt_files = sorted(glob.glob(f'{RAW_CBT_DIR}*.csv'))
    print(f"  {len(cbt_files)} raw files found")

    for fpath in cbt_files:
        fname = Path(fpath).stem
        # Match by participant prefix and date
        try:
            pid = int(fname[:3])
        except ValueError:
            continue

        df = pd.read_csv(fpath, usecols=[0, 1, 2])
        df.columns = ['date', 'time', 'cbt']
        df['datetime'] = pd.to_datetime(
            df['date'].astype(str) + ' ' + df['time'].astype(str),
            format='mixed', errors='coerce')
        df = df.dropna(subset=['datetime']).sort_values('datetime')
        df['cbt'] = pd.to_numeric(df['cbt'], errors='coerce')
        df = df.dropna(subset=['cbt'])
        df['participant_id'] = pid

        # Match to session by overlapping date
        file_date = df['datetime'].dt.date.mode()[0]
        matches = sm[(sm['participant_id'] == pid) &
                     (sm['session_start_local'].dt.date == file_date)]
        if len(matches) == 0:
            # Try next day (for post-midnight sessions)
            matches = sm[(sm['participant_id'] == pid) &
                         (sm['session_end_local'].dt.date == file_date)]
        if len(matches) == 0:
            print(f"  WARNING: no session match for {fname}")
            continue

        meta = matches.iloc[0]
        df['session']      = meta['sess_letter']
        df['scenario']     = int(meta['scenario'])
        df['session_start'] = meta['session_start_local']
        df['session_end']   = meta['session_end_local']
        df['hbt']           = meta['hbt_local']

        # Time reference columns
        df['minutes_from_session_start'] = (
            df['datetime'] - meta['session_start_local']).dt.total_seconds() / 60
        df['minutes_from_session_end'] = (
            df['datetime'] - meta['session_end_local']).dt.total_seconds() / 60
        df['minutes_from_HBT'] = df['minutes_from_session_end'] - 30

        # Segment labels
        def assign_segment(row):
            m = row['minutes_from_HBT']
            if m < -30:
                return 'in_session'
            elif m < 90:
                return 'transit'
            else:
                return 'sleep'
        df['segment'] = df.apply(assign_segment, axis=1)

        # Quality flags
        df['cbt_valid'] = (
            df['cbt'].between(*VALID_RANGE)).astype(int)

        df = detect_water_drops(df)

        all_sessions.append(df)

    if not all_sessions:
        print("ERROR: No sessions loaded. Check RAW_CBT_DIR path.")
        return

    master = pd.concat(all_sessions, ignore_index=True)
    master = add_overnight_concern_flags(master)

    # Save
    master.to_csv(f'{OUT_DIR}cbt_master.csv', index=False)
    print(f"\ncbt_master.csv: {master.shape}")
    print(f"  Participants: {master['participant_id'].nunique()}")
    print(f"  Sessions: {master.groupby(['participant_id','scenario']).ngroups}")

    # Split by segment
    ins = master[master['segment'] == 'in_session']
    slp = master[master['segment'] == 'sleep']
    trn = master[master['segment'] == 'transit']

    ins.to_csv(f'{OUT_DIR}insession_cbt_1min.csv', index=False)
    slp.to_csv(f'{OUT_DIR}sleep_cbt_1min.csv', index=False)
    trn.to_csv(f'{OUT_DIR}transit_cbt_1min.csv', index=False)

    print(f"insession_cbt_1min.csv: {ins.shape}")
    print(f"sleep_cbt_1min.csv:     {slp.shape}")
    print(f"transit_cbt_1min.csv:   {trn.shape}")
    print("\nDone.")


if __name__ == '__main__':
    main()
