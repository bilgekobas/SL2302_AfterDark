# data/qc

Quality control datasets used in supplementary analyses (Supplementary Table S4
and Supplementary Figure S3 in the manuscript).

---

## Files

| File | Rows | Description |
|------|------|-------------|
| `qc_correlation_matrix_data.csv` | 42 | Combined session-level data for Spearman correlation analyses. Contains log(melatonin), delta-RMSSD, slope-to-nadir, nadir depth, and cooling onset per session. Used to compute both pooled and within-person demeaned correlations (Supp. Table S4). |
| `qc_melatonin_raw_timecourse.csv` | 600 | Raw melatonin concentration per timepoint (TP1–10) across all sessions, post P112 label correction. Used for visualisation (Fig. 8c) and verification of the correction. |
| `qc_melatonin_cbt_combined.csv` | 50 | Merged per-session dataset: melatonin metrics joined to overnight CBT metrics. Used for within-person scatter plots (Fig. 8a–b) showing melatonin vs slope-to-nadir and nadir depth. |

---

## Interpretation note — qc_correlation_matrix_data.csv

The weak pooled Spearman correlations between log(melatonin) and overnight CBT metrics
(r = −0.13 to −0.04, all ns) are expected and do not contradict the LME trajectory
result (p < 0.001). The LME uses ~3,000 within-person datapoints and controls for
individual CBT baselines via the random intercept, isolating the melatonin-associated
difference in the *rate* of overnight CBT change. The session-level summary metric
(slope-to-nadir) lacks this temporal resolution.

See Supplementary Table S4 and Methods (Statistical analysis section) for full explanation.
