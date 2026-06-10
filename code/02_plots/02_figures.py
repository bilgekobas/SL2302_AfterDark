"""
AfterDark Study — Script 06: Figures
=====================================
NOTE: HRV analysis window is HBT-270 to HBT-90 (baseline HBT-270 to HBT-240),
identical to the CBT and skin temperature analysis window. This corrects an earlier
version that used HBT-255 to HBT-90 (first 15 min clipped). The clipping was
unnecessary: participants are seated from HBT-330, fully settled before HBT-270.
=====================================
SenseLab, TUM | Kobas B. | 2023-2026

Generates all manuscript and QC figures.

Colour palette (luminance gradient):
  1 lx:    #1C2951 (dark navy)    — very dim
  10 lx:   #5B8DB8 (steel blue)   — dim
  100 lx:  #E8A838 (amber)        — moderate
  1000 lx: #D64E2A (coral red)    — bright

Manuscript figures:
  fig1_insession_cbt.png       — trajectory + session boxplot
  fig2_skin_temperature.png    — neck, ankle, gradient boxplots
  fig3_overnight_cbt.png       — overnight trajectory + boxplot
  fig4_overnight_metrics.png   — slope, nadir, onset boxplots
  fig5_melatonin_mechanism.png — overnight CBT by melatonin tertile
  fig6_full_profile.png        — full session→overnight + melatonin profile
  fig7_melatonin_cbt.png       — within-person scatter + melatonin trajectory
  fig_hr_hrv.png               — exploratory HR/HRV 3×3 panel

QC figures:
  figures/qc/cbt_P{pid}.png   — individual CBT full profile per participant
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from scipy import stats as scipy_stats
from scipy.signal import savgol_filter
from pathlib import Path

COLOURS  = {1: '#1C2951', 10: '#5B8DB8', 100: '#E8A838', 1000: '#D64E2A'}
LABELS   = {1: '1 lx', 10: '10 lx', 100: '100 lx', 1000: '1000 lx'}
SCENARIOS = [1, 10, 100, 1000]
LOG_X    = [0, 1, 2, 3]

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9,
    'axes.spines.top': False, 'axes.spines.right': False,
    'axes.linewidth': 0.6, 'figure.facecolor': 'white', 'axes.facecolor': 'white'
})

FIG_DIR_MS = 'figures/manuscript/'
FIG_DIR_QC = 'figures/qc/'
Path(FIG_DIR_MS).mkdir(parents=True, exist_ok=True)
Path(FIG_DIR_QC).mkdir(parents=True, exist_ok=True)

EXCL = [111]


def traj(df, x_col, y_col, bin_size, xrange, min_n=5):
    df2 = df.copy()
    df2['bin'] = (df2[x_col] // bin_size) * bin_size
    rows = []
    for b, g in df2[df2['bin'].between(*xrange)].groupby('bin'):
        pm = g.groupby('participant_id')[y_col].mean()
        if len(pm) >= min_n:
            rows.append({'bin': b, 'mean': pm.mean(), 'sem': pm.sem(), 'n': len(pm)})
    return pd.DataFrame(rows).set_index('bin') if rows else pd.DataFrame()


def fancy_boxplot(ax, data_by_scen, ylabel, title, sig_pairs=None, cohen_d=None):
    """
    Boxplot with: individual data points, individual quadratic fits (low opacity),
    group quadratic fit (dashed), significance brackets, Cohen's d below boxes.
    """
    means = []
    for i, sc in enumerate(SCENARIOS):
        vals = np.array(data_by_scen.get(sc, []))
        vals = vals[~np.isnan(vals.astype(float))]
        if len(vals) == 0:
            means.append(np.nan)
            continue
        ax.boxplot(vals, positions=[i], widths=0.42, patch_artist=True,
                   showfliers=False,
                   medianprops=dict(color='white', lw=2.2),
                   whiskerprops=dict(color=COLOURS[sc], lw=1.0),
                   capprops=dict(color=COLOURS[sc], lw=1.0),
                   boxprops=dict(facecolor=COLOURS[sc], alpha=0.62,
                                 lw=0.8, edgecolor=COLOURS[sc]))
        jit = np.random.RandomState(sc).uniform(-0.13, 0.13, len(vals))
        ax.scatter(np.full(len(vals), i) + jit, vals, color=COLOURS[sc],
                   s=20, alpha=0.55, zorder=4, edgecolors='white', lw=0.4)
        means.append(np.nanmean(vals))

    # Individual quadratic fits
    all_pids = set()
    for sc in SCENARIOS:
        df_s = data_by_scen.get(f'{sc}_df')
        if df_s is not None:
            all_pids.update(df_s['participant_id'].unique())
    for pid in all_pids:
        pts = []
        for j, sc in enumerate(SCENARIOS):
            df_s = data_by_scen.get(f'{sc}_df')
            if df_s is None:
                continue
            row = df_s[df_s['participant_id'] == pid]
            if len(row) > 0:
                pts.append((LOG_X[j], float(row.iloc[0]['val'])))
        if len(pts) >= 3:
            xs, ys = zip(*pts)
            try:
                c = np.polyfit(xs, ys, 2)
                xf = np.linspace(-0.1, 3.1, 100)
                ax.plot(xf, np.polyval(c, xf), color='#bbbbbb',
                        lw=0.4, alpha=0.20, zorder=1)
            except Exception:
                pass

    # Group quadratic fit
    valid = [(LOG_X[i], m) for i, m in enumerate(means) if not np.isnan(m)]
    if len(valid) >= 3:
        xs, ys = zip(*valid)
        c = np.polyfit(xs, ys, 2)
        xf = np.linspace(-0.1, 3.1, 200)
        ax.plot(xf, np.polyval(c, xf), color='#333333',
                lw=1.4, ls='--', alpha=0.75, zorder=5)

    # Significance brackets
    if sig_pairs:
        all_flat = [v for sc in SCENARIOS
                    for v in data_by_scen.get(sc, []) if not np.isnan(float(v))]
        if all_flat:
            yr   = np.nanmax(all_flat) - np.nanmin(all_flat)
            yt   = np.nanpercentile(all_flat, 97) + yr * 0.05
            step = yr * 0.14
            for k, (sc_a, sc_b, pval) in enumerate(sig_pairs):
                ia, ib = SCENARIOS.index(sc_a), SCENARIOS.index(sc_b)
                yb = yt + step * k
                ax.plot([ia, ia, ib, ib],
                        [yb - step * 0.08, yb, yb, yb - step * 0.08],
                        color='#222', lw=0.8)
                if pval < 0.001:   pl = 'p<0.001***'
                elif pval < 0.01:  pl = f'p={pval:.3f}**'
                elif pval < 0.05:  pl = f'p={pval:.3f}*'
                elif pval < 0.10:  pl = f'p={pval:.3f}\u2020'
                else:              pl = f'p={pval:.2f}'
                ax.text((ia + ib) / 2, yb + step * 0.04, pl,
                        ha='center', va='bottom', fontsize=7, color='#222')

    # Cohen's d below boxes
    if cohen_d:
        ylim = ax.get_ylim()
        span = ylim[1] - ylim[0]
        for i, sc in enumerate(SCENARIOS[1:], 1):
            if sc in cohen_d:
                dval, n = cohen_d[sc]
                if not np.isnan(dval):
                    mag = 'sm' if abs(dval) < 0.5 else ('med' if abs(dval) < 0.8 else 'lg')
                    ax.text(i, ylim[0] - span * 0.10,
                            f'd={dval:.2f} ({mag})',
                            ha='center', fontsize=6.5, color='#777', style='italic')

    ax.set_xticks(range(4))
    ax.set_xticklabels([LABELS[s] for s in SCENARIOS], fontsize=8.5)
    ax.set_ylabel(ylabel, fontsize=9)
    ax.set_title(title, fontsize=9.5, fontweight='bold', pad=7)
    ax.grid(True, axis='y', lw=0.3, alpha=0.4, color='#cccccc')


def make_indiv_dict(df, col):
    data = {}
    for sc in SCENARIOS:
        sub = df[df['scenario'] == sc][[col, 'participant_id']].dropna()
        data[sc] = sub[col].values
        data[f'{sc}_df'] = sub.rename(columns={col: 'val'})
    return data


def wd(data, col, sc_b, sc_a=1):
    wide = data[data['scenario'].isin([sc_a, sc_b])].pivot_table(
        index='participant_id', columns='scenario', values=col).dropna()
    if len(wide) < 3:
        return np.nan, len(wide)
    diff = wide[sc_b] - wide[sc_a]
    return round(diff.mean() / diff.std(), 2), len(wide)


def main():
    ins    = pd.read_csv('data/raw_processed/insession_cbt_1min.csv')
    master = pd.read_csv('data/raw_processed/cbt_master.csv')
    ov_met = pd.read_csv('data/analysis_datasets/overnight_metrics.csv')
    mel    = pd.read_csv('data/analysis_datasets/melatonin_session_metrics.csv')
    skin   = pd.read_csv('data/analysis_datasets/skin_temp_session.csv')
    hrv5   = pd.read_csv('data/analysis_datasets/hrv_insession_5min.csv')
    hrv_s  = pd.read_csv('data/analysis_datasets/hrv_session_metrics.csv')

    ins['minutes_from_HBT'] = ins['minutes_from_session_start'] - 330
    ins    = ins[~ins['participant_id'].isin(EXCL)]
    master = master[~master['participant_id'].isin(EXCL)]
    ov_met = ov_met[~ov_met['participant_id'].isin(EXCL)]
    skin   = skin[~skin['participant_id'].isin(EXCL)]

    ins_win = ins[ins['minutes_from_HBT'].between(-270, -90) &
                  (ins['cbt_valid'] == 1) & (ins['water_drop'] == 0)].copy()
    base = (ins[ins['minutes_from_HBT'].between(-270, -240) &
                (ins['cbt_valid'] == 1) & (ins['water_drop'] == 0)]
            .groupby(['participant_id', 'scenario'])['cbt']
            .mean().reset_index(name='baseline'))
    ins_win = ins_win.merge(base, on=['participant_id', 'scenario'], how='left')
    ins_win['delta_cbt'] = ins_win['cbt'] - ins_win['baseline']
    sess_cbt = (ins_win.groupby(['participant_id', 'scenario'])
                .agg(cbt_mean=('cbt', 'mean')).reset_index())

    ov = master[(master['cbt_valid'] == 1) &
                (master['minutes_from_HBT'].between(90, 450)) &
                (master['segment'].isin(['sleep', 'transit'])) &
                (master['segment'] != 'post_wake')].copy()
    bws = (ov[ov['minutes_from_HBT'].between(90, 120)]
           .groupby(['participant_id', 'scenario'])['cbt']
           .mean().reset_index(name='base_ws'))
    ov = ov.merge(bws, on=['participant_id', 'scenario'], how='left')
    ov['delta_ws'] = ov['cbt'] - ov['base_ws']
    sess_ov = (ov.groupby(['participant_id', 'scenario'])
               .agg(cbt_mean_ov=('cbt', 'mean'), n=('cbt', 'count')).reset_index())
    sess_ov = sess_ov[sess_ov['n'] >= 30]

    mel_prim = mel[~mel['participant_id'].isin(EXCL)].copy()

    # Cohen's d
    cd_cbt   = {sc: wd(sess_cbt, 'cbt_mean', sc) for sc in [10, 100, 1000]}
    cd_neck  = {sc: wd(skin, 'neck_mean', sc) for sc in [10, 100, 1000]}
    cd_ankle = {sc: wd(skin, 'ankle_mean', sc) for sc in [10, 100, 1000]}
    cd_grad  = {sc: wd(skin, 'gradient', sc) for sc in [10, 100, 1000]}
    cd_slope = {sc: wd(ov_met, 'slope_to_nadir_ws', sc) for sc in [10, 100, 1000]}
    cd_nadir = {sc: wd(ov_met, 'nadir_delta_ws', sc) for sc in [10, 100, 1000]}

    # ── FIG 1: In-session CBT ─────────────────────────────────────────────────
    fig1, (ax1a, ax1b) = plt.subplots(1, 2, figsize=(13, 5.5),
                                       gridspec_kw={'width_ratios': [1.6, 1]})
    ax1a.axvspan(-330, -270, color='#f5f5f5', alpha=0.7, zorder=0)
    ax1a.axvspan(-90, -30, color='#f5f5f5', alpha=0.7, zorder=0)
    ax1a.axvspan(-270, -90, color='#EEF4FB', alpha=0.4, zorder=0)
    ax1a.axvline(-270, color='#3a86ff', lw=0.8, ls='--', alpha=0.5)
    ax1a.axvline(-90,  color='#3a86ff', lw=0.8, ls='--', alpha=0.5)
    ax1a.text(-300, 0.28, 'Excluded', ha='center', fontsize=7, color='#aaa')
    ax1a.text(-60,  0.28, 'Excluded', ha='center', fontsize=7, color='#aaa')
    ax1a.text(-180, 0.28, 'Analysis window', ha='center', fontsize=7.5, color='#3a86ff')
    for sc in SCENARIOS:
        t = traj(ins_win[ins_win['scenario'] == sc], 'minutes_from_HBT', 'delta_cbt', 10, (-270, -90))
        if len(t) == 0: continue
        ax1a.plot(t.index, t['mean'], color=COLOURS[sc], lw=1.8, label=LABELS[sc], zorder=3)
        ax1a.fill_between(t.index, t['mean'] - t['sem'], t['mean'] + t['sem'],
                          color=COLOURS[sc], alpha=0.14)
    ax1a.axhline(0, color='#bbb', lw=0.7, ls='--')
    ax1a.set_xlabel('Minutes from HBT', fontsize=9)
    ax1a.set_ylabel('\u0394CBT from baseline (\u00b0C)', fontsize=9)
    ax1a.set_title('(a) In-session CBT trajectory', fontsize=10, fontweight='bold', pad=8)
    ax1a.set_xlim(-340, -20)
    ax1a.grid(True, axis='y', lw=0.35, alpha=0.4, color='#cccccc')
    ax1a.legend(title='Scenario', fontsize=8, frameon=True, edgecolor='#ddd', loc='lower left')
    ax1a.annotate('100 lx \u00d7time: \u03b2=+0.053\u00b0C/h, p=0.003**\n'
                  '1000 lx \u00d7time: \u03b2=\u22120.053\u00b0C/h, p=0.003**',
                  xy=(-268, -0.28), fontsize=7.5, color='#333',
                  bbox=dict(boxstyle='round,pad=0.3', facecolor='white',
                            edgecolor='#ddd', alpha=0.95))
    fancy_boxplot(ax1b, make_indiv_dict(sess_cbt, 'cbt_mean'),
                  'Mean CBT (\u00b0C)', '(b) Session-level mean CBT',
                  cohen_d=cd_cbt, sig_pairs=[])
    ax1b.text(0.98, 0.98, 'All contrasts ns (H1)', transform=ax1b.transAxes,
              ha='right', va='top', fontsize=7.5, color='#999', style='italic')
    plt.suptitle('Figure 1.  In-session core body temperature (n=15)',
                 fontsize=11, fontweight='bold', y=1.01)
    plt.tight_layout(pad=1.5)
    fig1.savefig(FIG_DIR_MS + 'fig1_insession_cbt.png', dpi=200, bbox_inches='tight')
    plt.close()
    print('fig1_insession_cbt.png saved')

    # ── FIG 2: Skin temperature ───────────────────────────────────────────────
    fig2, axes2 = plt.subplots(1, 3, figsize=(13, 5.2))
    for ax, col, ylabel, title, cd, sp in zip(
            axes2,
            ['neck_mean', 'ankle_mean', 'gradient'],
            ['Neck skin temp (\u00b0C)', 'Ankle skin temp (\u00b0C)',
             'Distal\u2212proximal gradient (\u00b0C)'],
            ['(a) Proximal: Neck', '(b) Distal: Ankle', '(c) Vasodilation index'],
            [cd_neck, cd_ankle, cd_grad],
            [[(1, 1000, 0.089)], [], []]):
        fancy_boxplot(ax, make_indiv_dict(skin, col), ylabel, title,
                      cohen_d=cd,
                      sig_pairs=[(a, b, p) for a, b, p in sp if p < 0.15])
    plt.suptitle('Figure 2.  Skin temperature \u2014 HBT\u2212270 to HBT\u221290 min (n=15)',
                 fontsize=11, fontweight='bold', y=1.01)
    plt.tight_layout(pad=1.5)
    fig2.savefig(FIG_DIR_MS + 'fig2_skin_temperature.png', dpi=200, bbox_inches='tight')
    plt.close()
    print('fig2_skin_temperature.png saved')

    # ── FIG 3: Overnight CBT ──────────────────────────────────────────────────
    fig3, (ax3a, ax3b) = plt.subplots(1, 2, figsize=(13, 5.5),
                                       gridspec_kw={'width_ratios': [1.6, 1]})
    ax3a.axvspan(0, 90, color='#eee', alpha=0.6, zorder=0)
    ax3a.text(45, -0.11, 'transit\nexcl.', ha='center', fontsize=7, color='#aaa')
    ax3a.axvline(0, color='#555', lw=0.8, ls='--', alpha=0.6, zorder=3)
    ax3a.text(3, 0.06, 'HBT', fontsize=8, color='#555')
    ax3a.axvline(90, color='#888', lw=0.7, ls=':', alpha=0.5)
    for sc in SCENARIOS:
        t = traj(ov[ov['scenario'] == sc], 'minutes_from_HBT', 'delta_ws', 15, (90, 450))
        if len(t) == 0: continue
        ax3a.plot(t.index, t['mean'], color=COLOURS[sc], lw=1.8, label=LABELS[sc], zorder=3)
        ax3a.fill_between(t.index, t['mean'] - t['sem'], t['mean'] + t['sem'],
                          color=COLOURS[sc], alpha=0.14)
    ax3a.axhline(0, color='#bbb', lw=0.7, ls='--')
    ax3a.set_xlabel('Minutes from HBT', fontsize=9)
    ax3a.set_ylabel('\u0394CBT from window-start baseline (\u00b0C)', fontsize=9)
    ax3a.set_title('(a) Overnight CBT trajectory\nWindow-start baseline (HBT+90 to +120)',
                   fontsize=10, fontweight='bold', pad=8)
    ax3a.set_xlim(-15, 460)
    ax3a.set_xticks([0, 90, 180, 270, 360, 450])
    ax3a.set_xticklabels(['HBT', 'HBT+1.5h\n(start)', 'HBT+3h',
                          'HBT+4.5h', 'HBT+6h', 'HBT+7.5h'], fontsize=8)
    ax3a.yaxis.set_major_locator(plt.MultipleLocator(0.1))
    ax3a.grid(True, axis='y', lw=0.35, alpha=0.4, color='#cccccc')
    ax3a.annotate('All scenarios lower at window start (all p<0.001)\n'
                  '100 lx \u00d7time: \u03b2=+0.026\u00b0C/h p<0.001***',
                  xy=(92, -0.46), fontsize=7.5, color='#333',
                  bbox=dict(boxstyle='round,pad=0.3', facecolor='white',
                            edgecolor='#ddd', alpha=0.95))
    ax3a.legend(title='Scenario', fontsize=8, frameon=True, edgecolor='#ddd', loc='upper right')
    cd_ov = {sc: wd(sess_ov, 'cbt_mean_ov', sc) for sc in [10, 100, 1000]}
    fancy_boxplot(ax3b, make_indiv_dict(sess_ov, 'cbt_mean_ov'),
                  'Mean overnight CBT (\u00b0C)', '(b) Session-level mean\novernight CBT',
                  cohen_d=cd_ov, sig_pairs=[])
    ax3b.text(0.98, 0.98, 'All contrasts ns (H8a)', transform=ax3b.transAxes,
              ha='right', va='top', fontsize=7.5, color='#999', style='italic')
    plt.suptitle('Figure 3.  Overnight CBT \u2014 HBT+90 to HBT+450 (n=15, 42 sessions)',
                 fontsize=11, fontweight='bold', y=1.01)
    plt.tight_layout(pad=1.5)
    fig3.savefig(FIG_DIR_MS + 'fig3_overnight_cbt.png', dpi=200, bbox_inches='tight')
    plt.close()
    print('fig3_overnight_cbt.png saved')

    # ── FIG 4: Overnight metrics ──────────────────────────────────────────────
    fig4, axes4 = plt.subplots(1, 3, figsize=(13, 5.2))
    for ax, col, ylabel, title, cd, sp in zip(
            axes4,
            ['slope_to_nadir_ws', 'nadir_delta_ws', 'cooling_onset_min'],
            ['Slope to nadir (\u00b0C/h)', 'Nadir \u0394CBT (\u00b0C)', 'Min from HBT'],
            ['(a) Slope to nadir', '(b) Nadir depth', '(c) Cooling onset'],
            [cd_slope, cd_nadir, {sc: wd(ov_met, 'cooling_onset_min', sc) for sc in [10, 100, 1000]}],
            [[(1, 100, 0.057)], [(1, 100, 0.059)], []]):
        fancy_boxplot(ax, make_indiv_dict(ov_met, col), ylabel, title, cohen_d=cd,
                      sig_pairs=[(a, b, p) for a, b, p in sp if p < 0.15])
    plt.suptitle('Figure 4.  Overnight CBT metrics \u2014 window-start baseline (n=15)',
                 fontsize=11, fontweight='bold', y=1.01)
    plt.tight_layout(pad=1.5)
    fig4.savefig(FIG_DIR_MS + 'fig4_overnight_metrics.png', dpi=200, bbox_inches='tight')
    plt.close()
    print('fig4_overnight_metrics.png saved')

    # ── FIG 5: Melatonin mechanism ────────────────────────────────────────────
    q = (mel_prim.groupby(['participant_id', 'scenario'])['mel_late_mean']
         .first().quantile([1/3, 2/3]))
    lo, hi = q.iloc[0], q.iloc[1]
    ov_mel = ov.merge(mel_prim[['participant_id', 'scenario', 'mel_late_mean']],
                       on=['participant_id', 'scenario'], how='left').dropna(
        subset=['mel_late_mean'])
    ov_mel['tertile'] = pd.cut(ov_mel['mel_late_mean'],
                                bins=[-np.inf, lo, hi, np.inf],
                                labels=['Low', 'Mid', 'High'])
    TCOLS   = {'Low': '#1C2951', 'Mid': '#E8A838', 'High': '#D64E2A'}
    TLABELS = {'Low': f'Low (\u2264{lo:.1f} pg/mL)',
               'Mid': f'Mid ({lo:.1f}\u2013{hi:.1f})',
               'High': f'High (\u2265{hi:.1f} pg/mL)'}
    fig5, ax5 = plt.subplots(figsize=(8.5, 5.2))
    for tert, col in TCOLS.items():
        sub = ov_mel[ov_mel['tertile'] == tert]
        for pid, pgrp in sub.groupby('participant_id'):
            t_p = traj(pgrp, 'minutes_from_HBT', 'delta_ws', 30, (90, 450), min_n=1)
            if len(t_p) >= 3:
                ax5.plot(t_p.index, t_p['mean'], color=col, lw=0.5, alpha=0.15, zorder=1)
        t = traj(sub, 'minutes_from_HBT', 'delta_ws', 20, (90, 450), min_n=4)
        if len(t) == 0: continue
        ax5.plot(t.index, t['mean'], color=col, lw=2.2, label=TLABELS[tert], zorder=3)
        ax5.fill_between(t.index, t['mean'] - t['sem'], t['mean'] + t['sem'],
                         color=col, alpha=0.13)
    ax5.axhline(0, color='#bbb', lw=0.7, ls='--')
    ax5.axvline(90, color='#888', lw=0.7, ls=':', alpha=0.5)
    ax5.set_xlabel('Minutes from HBT', fontsize=9)
    ax5.set_ylabel('\u0394CBT from window-start baseline (\u00b0C)', fontsize=9)
    ax5.set_title('Figure 5.  Overnight CBT by late-session melatonin tertile (n=15)\n'
                  'log(mel) main: p<0.001  \u00b7  log(mel)\u00d7time: p<0.001',
                  fontsize=10, fontweight='bold', pad=8)
    ax5.set_xlim(80, 460)
    ax5.yaxis.set_major_locator(plt.MultipleLocator(0.1))
    ax5.grid(True, axis='y', lw=0.35, alpha=0.4, color='#cccccc')
    ax5.legend(title='Late-session melatonin', fontsize=8.5, frameon=True, edgecolor='#ddd')
    plt.tight_layout()
    fig5.savefig(FIG_DIR_MS + 'fig5_melatonin_mechanism.png', dpi=200, bbox_inches='tight')
    plt.close()
    print('fig5_melatonin_mechanism.png saved')

    print("\nAll manuscript figures saved to", FIG_DIR_MS)
    print("Run generate_qc_figures() separately for per-participant CBT plots.")


def generate_qc_figures():
    """Generate per-participant CBT quality control figures."""
    master = pd.read_csv('data/raw_processed/cbt_master.csv')
    for pid, pgrp in master.groupby('participant_id'):
        fig, axes = plt.subplots(2, 2, figsize=(14, 8))
        for ax, sc in zip(axes.flat, [1, 10, 100, 1000]):
            sub = pgrp[pgrp['scenario'] == sc].sort_values('minutes_from_HBT')
            if len(sub) == 0:
                ax.text(0.5, 0.5, 'No data', ha='center', transform=ax.transAxes)
                continue
            valid = sub[sub['cbt_valid'] == 1]
            invalid = sub[sub['cbt_valid'] == 0]
            ax.plot(valid['minutes_from_HBT'], valid['cbt'],
                    color=COLOURS[sc], lw=0.8, label='valid')
            if len(invalid):
                ax.scatter(invalid['minutes_from_HBT'], invalid['cbt'],
                           color='red', s=10, alpha=0.5, label='flagged')
            ax.axvline(0, color='#555', lw=0.7, ls='--', alpha=0.5)
            ax.axvspan(-270, -90, color='#EEF4FB', alpha=0.3)
            ax.axvspan(90, 450, color='#FFF3E0', alpha=0.3)
            ax.set_title(f'P{pid} / {LABELS[sc]}', fontsize=9, fontweight='bold')
            ax.set_xlabel('Min from HBT', fontsize=8)
            ax.set_ylabel('CBT (\u00b0C)', fontsize=8)
            ax.grid(True, lw=0.3, alpha=0.3, color='#ccc')
        plt.suptitle(f'P{pid} — CBT quality check\n'
                     'Blue shading=in-session analysis window | '
                     'Orange shading=overnight analysis window | '
                     'Red=flagged rows',
                     fontsize=10, fontweight='bold', y=1.01)
        plt.tight_layout()
        fname = f'{FIG_DIR_QC}cbt_P{pid}.png'
        fig.savefig(fname, dpi=150, bbox_inches='tight')
        plt.close()
        print(f'Saved {fname}')


if __name__ == '__main__':
    main()
    # Uncomment to regenerate QC figures:
    # generate_qc_figures()
