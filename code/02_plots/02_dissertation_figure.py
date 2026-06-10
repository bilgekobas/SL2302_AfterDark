"""
AfterDark Study — Script 07: Dissertation Figure
=================================================
SenseLab, TUM | Kobas B. | 2023-2026

Generates the dissertation temporal footprint figure (two-panel delta-CBT):
  Left panel:  in-session ΔCBT — four conditions tightly overlapping (ns)
  Right panel: overnight ΔCBT — conditions diverge, 100 lx shallowest descent

This figure appears in the dissertation (What is comfort anyway?, Section 3.2)
to illustrate that indoor exposures around biological night have physiological
consequences that are expressed hours later during sleep, outside the exposure
window itself.

Key design decisions:
  - ΔCBT from session-start baseline (HBT-270 to HBT-240) rather than absolute
    temperature, to make between-condition differences visible on both panels
  - Overnight panel uses its own window-start baseline (HBT+90 to HBT+120)
    so all conditions start at zero and slope differences are the visual story
  - Same y-axis scale on both panels for honest comparison
  - Transit gap shown explicitly between panels

Outputs:
  figures/manuscript/fig_dissertation_temporal_footprint.png
  figures/manuscript/fig_dissertation_temporal_footprint.pdf
"""

import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams.update({
    'pdf.fonttype': 42, 'ps.fonttype': 42,
    'font.family': 'DejaVu Sans', 'font.size': 10,
    'axes.spines.top': False, 'axes.spines.right': False,
    'axes.linewidth': 0.7, 'figure.facecolor': 'white', 'axes.facecolor': 'white'
})
import matplotlib.pyplot as plt
import pandas as pd, numpy as np
import warnings; warnings.filterwarnings('ignore')

# ── Configuration ──────────────────────────────────────────────────────────────
CBT_MASTER   = 'data/raw_processed/cbt_master.csv'
OUT_DIR      = 'figures/manuscript/'
EXCL         = [111]

COLOURS = {1:'#1C2951', 10:'#5B8DB8', 100:'#E8A838', 1000:'#D64E2A'}
LABELS  = {1:'1 lx', 10:'10 lx', 100:'100 lx', 1000:'1000 lx'}
SCENARIOS = [1, 10, 100, 1000]

# Analysis windows
INS_WIN_START, INS_WIN_END   = -270, -90   # in-session analysis window
INS_BASE_START, INS_BASE_END = -270, -240  # in-session baseline (first 30 min)
OV_WIN_START,  OV_WIN_END    = 90,  450    # overnight analysis window
OV_BASE_START, OV_BASE_END   = 90,  120   # overnight window-start baseline

from pathlib import Path
Path(OUT_DIR).mkdir(parents=True, exist_ok=True)


def group_traj(df, y_col, xmin, xmax, bin_size=15, min_n=5):
    """Compute group mean ± SEM trajectory in binned time windows."""
    df2 = df.copy()
    df2['bin'] = (df2['minutes_from_HBT'] // bin_size) * bin_size
    rows = []
    for b, g in df2[df2['bin'].between(xmin, xmax)].groupby('bin'):
        pm = g.groupby('participant_id')[y_col].mean()
        if len(pm) >= min_n:
            rows.append({'bin': b, 'mean': pm.mean(), 'sem': pm.sem(), 'n': len(pm)})
    return pd.DataFrame(rows).sort_values('bin') if rows else pd.DataFrame()


def main():
    print("Loading CBT data...")
    master = pd.read_csv(CBT_MASTER)
    master = master[~master['participant_id'].isin(EXCL)]
    valid  = master[(master['cbt_valid'] == 1) & (master['water_drop'] == 0)].copy()
    print(f"  {len(valid)} valid rows, {valid['participant_id'].nunique()} participants")

    # ── In-session: ΔCBT from session-start baseline ──────────────────────────
    base_ins = (valid[valid['minutes_from_HBT'].between(INS_BASE_START, INS_BASE_END)]
                .groupby(['participant_id', 'scenario'])['cbt']
                .mean().reset_index(name='baseline'))
    valid = valid.merge(base_ins, on=['participant_id', 'scenario'], how='left')
    valid['delta_ins'] = valid['cbt'] - valid['baseline']

    # ── Overnight: ΔCBT from window-start baseline ───────────────────────────
    base_ov = (valid[valid['minutes_from_HBT'].between(OV_BASE_START, OV_BASE_END)]
               .groupby(['participant_id', 'scenario'])['cbt']
               .mean().reset_index(name='ov_baseline'))
    valid = valid.merge(base_ov, on=['participant_id', 'scenario'], how='left')
    valid['delta_ov'] = valid['cbt'] - valid['ov_baseline']

    # ── Figure ────────────────────────────────────────────────────────────────
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.2),
                                    gridspec_kw={'width_ratios': [1.5, 2], 'wspace': 0.08})
    y_lo, y_hi = -0.62, 0.42

    for ax in (ax1, ax2):
        ax.axhline(0, color='#bbbbbb', lw=0.8, ls='--', zorder=1)
        ax.set_ylim(y_lo, y_hi)
        ax.grid(True, axis='y', lw=0.3, alpha=0.4, color='#cccccc')

    # ── Left: in-session ──────────────────────────────────────────────────────
    ax1.set_facecolor('#EEF4FB')
    ax1.axvspan(-330, -270, color='white', alpha=0.5, zorder=0)
    ax1.text(-300, y_hi * 0.88, 'Meal\n(excl.)', ha='center', fontsize=7.5,
             color='#999', style='italic')
    ax1.axvspan(-270, -90, color='#D4E8F7', alpha=0.5, zorder=0)
    ax1.text(-180, y_hi * 0.88, 'CBT analysis window',
             ha='center', fontsize=8.5, color='#1a5276', fontweight='bold')
    ax1.axvspan(-90, -30, color='white', alpha=0.5, zorder=0)
    ax1.text(-60, y_hi * 0.88, 'excl.', ha='center', fontsize=7.5,
             color='#999', style='italic')

    for sc in SCENARIOS:
        t = group_traj(valid[valid['scenario'] == sc], 'delta_ins', -330, -30)
        if len(t) == 0: continue
        ax1.plot(t['bin'], t['mean'], color=COLOURS[sc], lw=2.0, label=LABELS[sc], zorder=4)
        ax1.fill_between(t['bin'], t['mean'] - t['sem'], t['mean'] + t['sem'],
                         color=COLOURS[sc], alpha=0.12, zorder=3)

    ax1.axvline(-30, color='#444', lw=1.2, ls='--', alpha=0.8, zorder=5)
    ax1.text(-28, y_lo + 0.04, 'Session\nend', fontsize=7.5, color='#444', ha='left')

    ax1.text(-180, -0.48,
             'Session-level mean CBT:\nall contrasts ns (p > 0.14)',
             ha='center', fontsize=8.5, color='#555',
             bbox=dict(boxstyle='round,pad=0.35', facecolor='white',
                       edgecolor='#aaa', alpha=0.92))

    ax1.set_xlim(-340, -25)
    ax1.set_xticks([-330, -270, -180, -90, -30])
    ax1.set_xticklabels(['HBT\u22125.5h\n(start)', 'HBT\u22124.5h', 'HBT\u22123h',
                         'HBT\u22121.5h', 'HBT\u22120.5h\n(end)'], fontsize=8)
    ax1.set_ylabel('\u0394CBT from session-start baseline (\u00b0C)', fontsize=10)
    ax1.set_title('During evening exposure', fontsize=11, fontweight='bold',
                  color='#1a5276', pad=8)
    ax1.legend(title='Illuminance\ncondition', fontsize=8.5, title_fontsize=9,
               frameon=True, edgecolor='#ccc', loc='lower left', ncol=2)

    # ── Right: overnight ──────────────────────────────────────────────────────
    ax2.set_facecolor('#FEF3E2')
    ax2.text(270, y_hi * 0.88, 'Overnight CBT analysis window',
             ha='center', fontsize=8.5, color='#7D5A00', fontweight='bold')

    for sc in SCENARIOS:
        t = group_traj(valid[valid['scenario'] == sc], 'delta_ov',
                       OV_WIN_START, OV_WIN_END, min_n=4)
        if len(t) == 0: continue
        ax2.plot(t['bin'], t['mean'], color=COLOURS[sc], lw=2.0, zorder=4)
        ax2.fill_between(t['bin'], t['mean'] - t['sem'], t['mean'] + t['sem'],
                         color=COLOURS[sc], alpha=0.12, zorder=3)

    ax2.annotate('100 lx: shallower descent\n(\u03b2=+0.026\u00b0C/h, p<0.001, d=0.90)',
                 xy=(310, -0.06), xytext=(375, 0.22),
                 fontsize=8.5, color=COLOURS[100], fontweight='bold',
                 arrowprops=dict(arrowstyle='->', color=COLOURS[100], lw=1.3),
                 bbox=dict(boxstyle='round,pad=0.3', facecolor='white',
                           edgecolor=COLOURS[100], alpha=0.92))

    ax2.set_xlim(85, 455)
    ax2.set_xticks([90, 180, 270, 360, 450])
    ax2.set_xticklabels(['HBT+1.5h\n(window start)', 'HBT+3h',
                         'HBT+4.5h', 'HBT+6h', 'HBT+7.5h'], fontsize=8)
    ax2.set_yticklabels([])
    ax2.set_title('During subsequent overnight sleep', fontsize=11,
                  fontweight='bold', color='#7D5A00', pad=8)

    fig.text(0.505, 0.50, '\u27f6  2h unmonitored\n      transit  \u27f6',
             ha='center', va='center', fontsize=8.5, color='#666',
             style='italic')
    fig.text(0.50, 0.01, 'Time relative to habitual bedtime',
             ha='center', fontsize=10.5)

    plt.suptitle(
        'Figure 18.  The temporal footprint of evening illuminance: '
        'in-session vs overnight core body temperature',
        fontsize=11, fontweight='bold', y=1.02)

    fig.savefig(OUT_DIR + 'fig_dissertation_temporal_footprint.png',
                dpi=220, bbox_inches='tight')
    fig.savefig(OUT_DIR + 'fig_dissertation_temporal_footprint.pdf',
                backend='pdf', bbox_inches='tight')
    plt.close()
    print("Saved fig_dissertation_temporal_footprint (.png and .pdf)")


if __name__ == '__main__':
    main()
