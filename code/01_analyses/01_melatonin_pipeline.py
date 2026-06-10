"""
AfterDark Study — Script 02: Melatonin Pipeline
================================================
SenseLab, TUM | Kobas B. | 2023-2026

Processes raw salivary melatonin radioimmunoassay data, applies the
P112 label correction, computes session-level metrics, and prepares
the melatonin covariate for LME analyses.

Key operations:
  - Load raw melatonin per timepoint (10 per session, TP1-10 = HBT-300 to HBT-30 min)
  - P112 label correction: swap 10lx/100lx labels (confirmed tube-swap;
    see Supplementary Note S1 in manuscript)
  - Compute session-level metrics:
      mel_late_mean: mean of TP7-10 (HBT-120 to HBT-30; primary predictor)
      mel_last:      TP10 only (HBT-30 min; end-of-session)
      mel_auc:       area under curve across session (TP1-10)
      mel_suppression_pct: vs each person's own 1lx late-session melatonin
  - Log-transform and grand-mean centre (log_mel_late_c) for LME models

Primary sample (n=15): excludes P111 (melatonin non-responder;
max 0.8 pg/mL vs group mean 13.4 pg/mL under 1lx; see participants.csv).

Outputs:
  data/analysis_datasets/melatonin_session_metrics.csv
  data/qc/melatonin_raw_timecourse.csv
"""

import pandas as pd
import numpy as np
from scipy.integrate import trapezoid
from pathlib import Path

# ── Configuration ──────────────────────────────────────────────────────────────
RAW_MELATONIN = 'raw_data/TUM_AfterDark_Final_Results.xlsx'
OUT_DIR       = 'data/analysis_datasets/'
QC_DIR        = 'data/qc/'
EXCL          = [111]   # excluded from primary analyses (melatonin non-responder)

# Timepoint → minutes from HBT mapping
# TP1 = HBT-300 min (session start), TP10 = HBT-30 min (session end)
TP_TO_HBT = {i: -300 + (i - 1) * 30 for i in range(1, 11)}

Path(OUT_DIR).mkdir(parents=True, exist_ok=True)
Path(QC_DIR).mkdir(parents=True, exist_ok=True)


def load_raw_melatonin(path):
    """Load and clean raw melatonin data."""
    df = pd.read_excel(path)
    df['Participant ID'] = df['Participant ID'].ffill()
    df = df[df['Sequential Number'].notna()].copy()
    df['participant_id'] = df['Participant ID'].astype(int)
    df['scenario_lx']   = df['Scenario'].str.replace('lux', '').astype(int)
    df['timepoint']     = df['Sequential Number'].astype(int)
    df['melatonin_pgml'] = pd.to_numeric(df['Melatonin pg/mL'], errors='coerce')
    return df[['participant_id', 'scenario_lx', 'timepoint',
                'melatonin_pgml']].rename(columns={'scenario_lx': 'scenario'})


def apply_p112_correction(mel):
    """
    Swap P112 melatonin labels for 10lx and 100lx sessions.

    Evidence: P112's 10lx profile (0.5 pg/mL) matched near-complete suppression
    (equivalent to 1000lx) while 100lx profile (1.9 pg/mL) was near dim-light
    levels. CBT trajectory cross-verification confirmed session dates and scenario
    assignments were correct; the melatonin tube labels were transposed in the
    laboratory. CBT data for P112 are unaffected.

    Documentation: Supplementary Note S1 in manuscript.
    """
    p112_10  = mel[(mel['participant_id'] == 112) & (mel['scenario'] == 10)].index
    p112_100 = mel[(mel['participant_id'] == 112) & (mel['scenario'] == 100)].index
    mel.loc[p112_10,  'scenario'] = 100
    mel.loc[p112_100, 'scenario'] = 10
    print("  P112 10lx/100lx melatonin labels swapped (tube-swap correction)")
    return mel


def compute_session_metrics(mel_ins):
    """Compute per-session melatonin summary metrics."""
    metrics = []
    for (pid, scen), grp in mel_ins.groupby(['participant_id', 'scenario']):
        grp = grp.sort_values('timepoint')
        late  = grp[grp['timepoint'] >= 7]['melatonin_pgml']
        last  = grp[grp['timepoint'] == 10]['melatonin_pgml'].values
        auc   = trapezoid(grp['melatonin_pgml'].values, grp['timepoint'].values)
        metrics.append({
            'participant_id': pid,
            'scenario':       scen,
            'mel_late_mean':  float(late.mean()),
            'mel_last':       float(last[0]) if len(last) > 0 else np.nan,
            'mel_auc':        float(auc),
            'n_samples':      len(grp),
        })
    return pd.DataFrame(metrics)


def main():
    print("Loading raw melatonin data...")
    mel_raw = load_raw_melatonin(RAW_MELATONIN)
    print(f"  {len(mel_raw)} timepoint rows loaded")
    print(f"  Participants: {sorted(mel_raw['participant_id'].unique())}")

    print("\nApplying P112 label correction...")
    mel_raw = apply_p112_correction(mel_raw)

    # Add HBT-relative time
    mel_raw['minutes_from_HBT'] = mel_raw['timepoint'].map(TP_TO_HBT)

    # Restrict to in-session timepoints (TP1-10)
    mel_ins = mel_raw[mel_raw['timepoint'].between(1, 10)].copy()

    # Save raw timecourse for QC
    mel_ins.to_csv(f'{QC_DIR}melatonin_raw_timecourse.csv', index=False)
    print(f"\nSaved melatonin_raw_timecourse.csv: {mel_ins.shape}")

    # Session-level metrics
    print("\nComputing session-level metrics...")
    mel_sess = compute_session_metrics(mel_ins)

    # Person-normalised suppression vs own 1lx
    ref = mel_sess[mel_sess['scenario'] == 1][['participant_id', 'mel_late_mean']].rename(
        columns={'mel_late_mean': 'mel_late_1lx'})
    mel_sess = mel_sess.merge(ref, on='participant_id', how='left')
    mel_sess['mel_suppression_pct'] = (
        1 - mel_sess['mel_late_mean'] / mel_sess['mel_late_1lx']) * 100

    # Log-transform and grand-mean centre within primary sample (excl P111)
    prim = mel_sess[~mel_sess['participant_id'].isin(EXCL)]
    grand_mean_log = np.log1p(prim['mel_late_mean']).mean()
    mel_sess['log_mel_late']  = np.log1p(mel_sess['mel_late_mean'])
    mel_sess['log_mel_late_c'] = mel_sess['log_mel_late'] - grand_mean_log

    mel_sess.to_csv(f'{OUT_DIR}melatonin_session_metrics.csv', index=False)
    print(f"Saved melatonin_session_metrics.csv: {mel_sess.shape}")

    print("\nGroup means (primary sample, excl P111):")
    print(prim.groupby('scenario')['mel_late_mean'].agg(['mean', 'std']).round(2))

    print("\nP112 after correction:")
    print(mel_sess[mel_sess['participant_id'] == 112][
        ['scenario', 'mel_late_mean', 'mel_suppression_pct']].sort_values('scenario'))

    print("\nDone.")


if __name__ == '__main__':
    main()
