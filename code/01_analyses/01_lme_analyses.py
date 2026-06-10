"""
AfterDark Study — Script 05: Linear Mixed-Effects Analyses
===========================================================
SenseLab, TUM | Kobas B. | 2023-2026

Runs all primary and exploratory LME models reported in the manuscript.
All models use REML estimation (statsmodels v0.14).

Model structure (all models):
  - Random intercept per participant
  - Fixed: illuminance scenario (categorical, reference = 1 lx),
           session order (centred at 2.5), sex (0=F, 1=M)
  - Trajectory models: add minutes_from_HBT (mean-centred within window)
    and scenario × time interactions as primary interest terms
  - Melatonin models: replace categorical scenario with log1p(mel_late_mean),
    grand-mean centred within primary sample

Primary sample: n=15 (P111 excluded; melatonin non-responder)
Primary scenario reference: 1 lx throughout

Hypotheses:
  MC    Thermal environment control (TSV)
  H1    In-session mean CBT
  H2    In-session CBT trajectory × time
  H3    Skin temperature (neck, ankle, gradient)
  H8a   Overnight mean CBT
  H8d   Overnight CBT trajectory × time
  H8e   Slope to nadir
  H8f   Cooling onset timing
  H8-mel Melatonin as overnight CBT trajectory covariate (exploratory)
  H-HR  Delta HR session-level and trajectory (exploratory)
  H-HRV Delta RMSSD trajectory (exploratory)

Outputs:
  Prints full model results to stdout.
  data/analysis_datasets/all_results_table.csv — compiled results table
"""

import pandas as pd
import numpy as np
import statsmodels.formula.api as smf
import warnings
warnings.filterwarnings('ignore')

# ── Configuration ──────────────────────────────────────────────────────────────
EXCL = [111]

# Paths
CBT_MASTER    = 'data/raw_processed/cbt_master.csv'
INSESS_CBT    = 'data/raw_processed/insession_cbt_1min.csv'
OV_METRICS    = 'data/analysis_datasets/overnight_metrics.csv'
MEL_METRICS   = 'data/analysis_datasets/melatonin_session_metrics.csv'
SKIN_TEMP     = 'data/analysis_datasets/skin_temp_session.csv'
HRV_5MIN      = 'data/analysis_datasets/hrv_insession_5min.csv'
HRV_SESSION   = 'data/analysis_datasets/hrv_session_metrics.csv'
PARTICIPANTS  = 'data/analysis_datasets/participants.csv'
SURVEYS       = 'data/analysis_datasets/insession_surveys.csv'
OUT_RESULTS   = 'data/analysis_datasets/all_results_table.csv'

# Analysis windows (minutes from HBT)
INS_START, INS_END   = -270, -90
INS_BASE_START, INS_BASE_END = -270, -240
OV_START, OV_END     = 90, 450
OV_BASE_START, OV_BASE_END  = 90, 120
HRV_START, HRV_END   = -270, -90   # identical to CBT and skin temp window
HRV_BASE_START, HRV_BASE_END = -270, -240  # first 30 min, same as CBT baseline


def fit(formula, data):
    """Fit LME with random intercept per participant, REML, robust optimiser."""
    d = data.dropna().reset_index(drop=True)
    return smf.mixedlm(formula, d, groups=d['participant_id']).fit(
        reml=True, method=['powell', 'nm', 'bfgs'])


def show(label, mdf, vlist, unit=''):
    """Print formatted model results."""
    print(f"\n{'='*65}")
    print(f"{label}")
    print(f"{'='*65}")
    print(f"  {'Variable':<38} {'beta':>8} {'SE':>7} {'z':>7} {'p':>8} {'CI95':>22} {'sig':>4}")
    for v in vlist:
        if v not in mdf.params:
            continue
        b  = mdf.params[v]
        se = mdf.bse[v]
        z  = mdf.tvalues[v]
        p  = mdf.pvalues[v]
        ci = mdf.conf_int().loc[v]
        sig = ('***' if p < .001 else '**' if p < .01 else '*' if p < .05
               else '†' if p < .10 else 'ns')
        print(f"  {v:<38} {b:>+8.4f} {se:>7.4f} {z:>7.3f} {p:>8.4f} "
              f"[{ci[0]:>+.3f},{ci[1]:>+.3f}] {sig:>4}")


def extract_results(label, mdf, vlist, unit=''):
    """Extract model results to dict for table."""
    rows = []
    for v in vlist:
        if v not in mdf.params:
            continue
        b  = mdf.params[v]
        se = mdf.bse[v]
        z  = mdf.tvalues[v]
        p  = mdf.pvalues[v]
        ci = mdf.conf_int().loc[v]
        sig = ('***' if p < .001 else '**' if p < .01 else '*' if p < .05
               else '†' if p < .10 else 'ns')
        rows.append({'hypothesis': label, 'variable': v,
                     'beta': round(b, 5), 'se': round(se, 5),
                     'z': round(z, 3), 'p': round(p, 4),
                     'ci_lo': round(ci[0], 4), 'ci_hi': round(ci[1], 4),
                     'sig': sig, 'unit': unit, 'n_obs': int(mdf.nobs)})
    return rows


def main():
    print("Loading data...")
    pt     = pd.read_csv(PARTICIPANTS)
    ins    = pd.read_csv(INSESS_CBT)
    master = pd.read_csv(CBT_MASTER)
    ov_met = pd.read_csv(OV_METRICS)
    mel    = pd.read_csv(MEL_METRICS)
    skin   = pd.read_csv(SKIN_TEMP)
    hrv5   = pd.read_csv(HRV_5MIN)
    hrv_s  = pd.read_csv(HRV_SESSION)
    surv   = pd.read_csv(SURVEYS)

    sex_map = dict(zip(pt['participant_id'], pt['sex'].map({'M': 1, 'F': 0})))

    ins['minutes_from_HBT'] = ins['minutes_from_session_start'] - 330
    for df in [ins, master, surv]:
        df['sex_bin']         = df['participant_id'].map(sex_map)
        df['session_order_c'] = df['session_order'] - 2.5
        df['scen_10']  = (df['scenario'] == 10).astype(int)
        df['scen_100'] = (df['scenario'] == 100).astype(int)
        df['scen_1k']  = (df['scenario'] == 1000).astype(int)

    # Apply primary sample exclusion
    ins    = ins[~ins['participant_id'].isin(EXCL)]
    master = master[~master['participant_id'].isin(EXCL)]
    surv   = surv[~surv['participant_id'].isin(EXCL)]
    skin   = skin[~skin['participant_id'].isin(EXCL)]
    ov_met = ov_met[~ov_met['participant_id'].isin(EXCL)]
    hrv_s  = hrv_s[~hrv_s['participant_id'].isin(EXCL)]
    hrv5   = hrv5[~hrv5['participant_id'].isin(EXCL)]

    # Skin sex/order
    so_map = ins.groupby(['participant_id', 'scenario'])['session_order'].first().reset_index()
    skin = skin.merge(so_map, on=['participant_id', 'scenario'], how='left', suffixes=('','_y'))
    if 'session_order_c' not in skin.columns:
        skin['session_order_c'] = skin['session_order'] - 2.5
    skin['sex_bin'] = skin['participant_id'].map(sex_map)

    # ── In-session analysis window ─────────────────────────────────────────────
    ins_win = ins[ins['minutes_from_HBT'].between(INS_START, INS_END) &
                  (ins['cbt_valid'] == 1) & (ins['water_drop'] == 0)].copy()

    ins_base = (ins[ins['minutes_from_HBT'].between(INS_BASE_START, INS_BASE_END) &
                    (ins['cbt_valid'] == 1) & (ins['water_drop'] == 0)]
                .groupby(['participant_id', 'scenario'])['cbt']
                .mean().reset_index(name='ins_baseline'))
    ins_win = ins_win.merge(ins_base, on=['participant_id', 'scenario'], how='left')
    ins_win['delta_cbt'] = ins_win['cbt'] - ins_win['ins_baseline']

    sess_cbt = (ins_win.groupby(['participant_id', 'scenario', 'session_order_c',
                                  'sex_bin', 'scen_10', 'scen_100', 'scen_1k'])
                .agg(cbt_mean=('cbt', 'mean')).reset_index())

    ins_win['time_5min'] = (ins_win['minutes_from_HBT'] // 5) * 5
    cbt5 = (ins_win.groupby(['participant_id', 'scenario', 'session_order_c', 'sex_bin',
                               'scen_10', 'scen_100', 'scen_1k', 'time_5min'])
            .agg(cbt=('cbt', 'mean')).reset_index())
    cbt5['time_c'] = cbt5['time_5min'] - cbt5['time_5min'].mean()

    # ── Overnight ─────────────────────────────────────────────────────────────
    ov = master[(master['cbt_valid'] == 1) &
                (master['minutes_from_HBT'].between(OV_START, OV_END)) &
                (master['segment'].isin(['transit', 'sleep', 'post_wake'])) &
                (master['segment'] != 'post_wake')].copy()
    ov['sex_bin']         = ov['participant_id'].map(sex_map)
    ov['session_order_c'] = ov['session_order'] - 2.5
    ov['scen_10']  = (ov['scenario'] == 10).astype(int)
    ov['scen_100'] = (ov['scenario'] == 100).astype(int)
    ov['scen_1k']  = (ov['scenario'] == 1000).astype(int)

    base_ws = (ov[ov['minutes_from_HBT'].between(OV_BASE_START, OV_BASE_END)]
               .groupby(['participant_id', 'scenario'])['cbt']
               .mean().reset_index(name='base_ws'))
    ov = ov.merge(base_ws, on=['participant_id', 'scenario'], how='left')
    ov['delta_ws'] = ov['cbt'] - ov['base_ws']

    ov['time_5min'] = (ov['minutes_from_HBT'] // 5) * 5
    ov5 = (ov.groupby(['participant_id', 'scenario', 'session_order_c', 'sex_bin',
                        'scen_10', 'scen_100', 'scen_1k', 'time_5min'])
           .agg(cbt=('cbt', 'mean')).reset_index())
    ov5['time_c'] = ov5['time_5min'] - ov5['time_5min'].mean()

    sess_ov = (ov.groupby(['participant_id', 'scenario', 'session_order_c', 'sex_bin',
                            'scen_10', 'scen_100', 'scen_1k'])
               .agg(cbt_mean=('cbt', 'mean'), n=('cbt', 'count')).reset_index())
    sess_ov = sess_ov[sess_ov['n'] >= 30]

    # Melatonin
    mel_prim = mel[~mel['participant_id'].isin(EXCL)].copy()
    grand_log = np.log1p(mel_prim['mel_late_mean']).mean()
    mel_prim['log_mel_c'] = np.log1p(mel_prim['mel_late_mean']) - grand_log
    ov5_mel = ov5.merge(mel_prim[['participant_id', 'scenario', 'log_mel_c']],
                         on=['participant_id', 'scenario'], how='left')

    # HRV baseline corrections
    hrv_win = hrv5[hrv5['minutes_from_HBT'].between(HRV_START, HRV_END)].copy()
    hrv_base = (hrv5[hrv5['minutes_from_HBT'].between(HRV_BASE_START, HRV_BASE_END)]
                .groupby(['participant_id', 'scenario'])
                .agg(base_rmssd=('rmssd_ms', 'mean'), base_hr=('mean_hr_bpm', 'mean'),
                     base_sdnn=('sdnn_ms', 'mean'))
                .reset_index())
    hrv_win = hrv_win.merge(hrv_base, on=['participant_id', 'scenario'], how='left')
    hrv_win['delta_hr']    = hrv_win['mean_hr_bpm'] - hrv_win['base_hr']
    hrv_win['delta_rmssd'] = hrv_win['rmssd_ms']    - hrv_win['base_rmssd']
    hrv_win['delta_sdnn']  = hrv_win['sdnn_ms']     - hrv_win['base_sdnn']

    hrv_win['time_5min'] = (hrv_win['minutes_from_HBT'] // 5) * 5
    hrv5t = (hrv_win.groupby(['participant_id', 'scenario', 'session_order_c', 'sex_bin',
                                'scen_10', 'scen_100', 'scen_1k', 'time_5min'])
             .agg(delta_hr=('delta_hr', 'mean'), delta_rmssd=('delta_rmssd', 'mean'),
                  delta_sdnn=('delta_sdnn', 'mean')).reset_index())
    hrv5t['time_c'] = hrv5t['time_5min'] - hrv5t['time_5min'].mean()

    hrv5t_mel = hrv5t.merge(mel_prim[['participant_id', 'scenario', 'log_mel_c']],
                              on=['participant_id', 'scenario'], how='left')

    surv['timepoint_c'] = surv['timepoint'] - surv['timepoint'].mean()
    ov_met['sex_bin'] = ov_met['participant_id'].map(sex_map)

    BASE = "~ scen_10+scen_100+scen_1k+session_order_c+sex_bin"

    # ── Run all models ─────────────────────────────────────────────────────────
    all_results = []
    SCEN_VARS = ['scen_10', 'scen_100', 'scen_1k']
    TRAJ_VARS = SCEN_VARS + ['time_c',
                              'scen_10:time_c', 'scen_100:time_c', 'scen_1k:time_c']

    print("\n" + "="*65)
    print("AfterDark — Primary LME Results (n=15, reference=1 lx)")
    print("="*65)

    # MC: TSV manipulation check
    m = fit(f"tsv ~ scen_10+scen_100+scen_1k+timepoint_c+session_order_c+sex_bin", surv)
    show("MC: Thermal sensation vote (manipulation check)", m, SCEN_VARS)
    all_results += extract_results("MC: TSV", m, SCEN_VARS, "TSV units")

    # H1: Mean in-session CBT
    m = fit(f"cbt_mean {BASE}", sess_cbt)
    show("H1: Mean in-session CBT", m, SCEN_VARS)
    all_results += extract_results("H1: Mean CBT", m, SCEN_VARS, "°C")

    # H2: CBT trajectory
    m = fit("cbt ~ (scen_10+scen_100+scen_1k)*time_c+session_order_c+sex_bin", cbt5)
    show("H2: In-session CBT trajectory", m, TRAJ_VARS)
    all_results += extract_results("H2: CBT trajectory", m, TRAJ_VARS, "°C / °C/h")

    # H3: Skin temperature
    for col, label in [('neck_mean', 'H3: Neck temperature'),
                        ('ankle_mean', 'H3: Ankle temperature'),
                        ('gradient', 'H3: Distal-proximal gradient')]:
        m = fit(f"{col} {BASE}", skin.dropna(subset=[col]))
        show(label, m, SCEN_VARS)
        all_results += extract_results(label, m, SCEN_VARS, "°C")

    # H8a: Mean overnight CBT
    m = fit(f"cbt_mean {BASE}", sess_ov)
    show("H8a: Mean overnight CBT", m, SCEN_VARS)
    all_results += extract_results("H8a: Mean overnight CBT", m, SCEN_VARS, "°C")

    # H8d: Overnight trajectory
    m = fit("cbt ~ (scen_10+scen_100+scen_1k)*time_c+session_order_c+sex_bin", ov5)
    show("H8d: Overnight CBT trajectory", m, TRAJ_VARS)
    all_results += extract_results("H8d: Overnight trajectory", m, TRAJ_VARS, "°C / °C/h")

    # H8e/f: Overnight metrics
    m_slope = fit(f"slope_to_nadir_ws {BASE}", ov_met)
    show("H8e: Slope to nadir (window-start baseline)", m_slope, SCEN_VARS)
    all_results += extract_results("H8e: Slope to nadir", m_slope, SCEN_VARS, "°C/h")

    m_onset = fit(f"cooling_onset_min {BASE}", ov_met)
    show("H8f: Cooling onset", m_onset, SCEN_VARS)
    all_results += extract_results("H8f: Cooling onset", m_onset, SCEN_VARS, "min")

    # H8-mel: Melatonin as overnight trajectory covariate (exploratory)
    m_mel = fit("cbt ~ log_mel_c*time_c+session_order_c+sex_bin", ov5_mel)
    show("H8-mel: Melatonin as overnight trajectory covariate [exploratory]",
         m_mel, ['log_mel_c', 'time_c', 'log_mel_c:time_c'])
    all_results += extract_results("H8-mel: Melatonin covariate", m_mel,
                                   ['log_mel_c', 'time_c', 'log_mel_c:time_c'], "°C / °C/h")

    # H-HR/HRV: Exploratory cardiac autonomic
    m_hr = fit(f"mean_hr {BASE}", hrv_s)
    show("H-HR: Session-level mean HR [exploratory]", m_hr, SCEN_VARS)
    all_results += extract_results("H-HR: Mean HR (session)", m_hr, SCEN_VARS, "bpm")

    m_rmssd = fit("delta_rmssd ~ (scen_10+scen_100+scen_1k)*time_c+session_order_c+sex_bin",
                   hrv5t)
    show("H-HRV: Delta-RMSSD trajectory [exploratory]", m_rmssd, TRAJ_VARS)
    all_results += extract_results("H-HRV: Delta-RMSSD trajectory", m_rmssd, TRAJ_VARS, "ms")

    m_mel_rmssd = fit("delta_rmssd ~ log_mel_c*time_c+session_order_c+sex_bin", hrv5t_mel)
    show("H-mel/HRV: Melatonin x RMSSD trajectory [exploratory]",
         m_mel_rmssd, ['log_mel_c', 'time_c', 'log_mel_c:time_c'])
    all_results += extract_results("H-mel/HRV: Melatonin x RMSSD", m_mel_rmssd,
                                   ['log_mel_c', 'time_c', 'log_mel_c:time_c'], "ms")

    # Save results table
    res_df = pd.DataFrame(all_results)
    res_df.to_csv(OUT_RESULTS, index=False)
    print(f"\n\nResults table saved: {OUT_RESULTS} ({len(res_df)} rows)")
    print("\nDone.")


if __name__ == '__main__':
    main()
