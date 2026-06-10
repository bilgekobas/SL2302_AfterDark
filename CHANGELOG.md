# Changelog

All significant analysis decisions, corrections, and version changes.

---

## June 2026 — Final analysis version (this repository)

### Corrections applied

**HRV analysis window corrected (critical)**
- Previous: HBT−255 to HBT−90 min (first 15 min clipped, baseline HBT−255 to HBT−240)
- Corrected: HBT−270 to HBT−90 min (baseline HBT−270 to HBT−240)
- Reason: The 15-minute settling clip was based on a false assumption. Participants are
  seated from session start at HBT−330; by HBT−270 they have been stationary for a full
  hour. No movement settling artefact exists at HBT−270.
- Impact: Session-level HR contrasts all become ns (all p > 0.18). Previously reported
  100 lx HR elevation (p = 0.041) was an artefact of the misaligned baseline and disappears.
  RMSSD level effects attenuated (10 lx: +30.3 → +14.0 ms; 100 lx: +35.9 → +17.5 ms).
  Trajectory slope interactions retain direction and significance.
- Files updated: 01_hrv_pipeline.py, 01_lme_analyses.py, 02_figures.py

**Skin temperature window clarified**
- Session-level means use raw CBT across HBT−270 to HBT−90 (no baseline subtraction).
  Individual differences are absorbed by the random intercept. No analysis issue existed;
  a caption error (HBT−255) was corrected to HBT−270.

### Data quality decisions (pre-specified)

**P111 excluded from primary analyses**
- Absent melatonin secretion across all four conditions (max 0.8 pg/mL under 1 lx vs
  group mean 13.4 pg/mL). Consistent with a non-functional photoperiodic response.
  P111 is retained in datasets with a flag column.

**P112 melatonin label correction**
- 10 lx and 100 lx melatonin sample labels were transposed (physical tube swap in lab).
- Confirmed by cross-referencing concentration trajectories against CBT data and session dates.
- CBT data for P112 unaffected. Labels corrected in 01_melatonin_pipeline.py.
- Full documentation: manuscript Supplementary Note S1.

**P101/P113 CBT file ordering**
- CBT files matched to sessions by date, not by filename letter order.
- Corrects a known ordering error in the v3 session metadata.

**9 overnight sessions excluded**
- Pre-specified physiological grounds (see overnight_concern column in cbt_master.csv):
  - P106 all 4 sessions: habitual wake time within the analysis window
  - P103 / 1 lx and 10 lx: late sleep onset
  - P102 / 10 lx and 100 lx: CBT nadir before window opens
  - P107 / 10 lx: fewer than 60 min valid coverage

**18 ECG sessions excluded**
- Implausible ABPMpro calibration timestamps (erroneous default device timestamps).
- Missingness not associated with overnight CBT metric differences (MW p > 0.25).
- See manuscript Supplementary Note S3.

### Statistical decisions

- No correction for multiple comparisons applied. Analyses follow a small set of
  mechanistically specified, directional contrasts; unadjusted p-values reported alongside
  effect sizes and 95% CIs. HRV and skin temperature analyses are pre-specified as exploratory.
- Melatonin entered as a continuous within-session covariate (substituting for categorical
  scenario) to test parsimony, not as a formal mediation analysis.

---

## Earlier versions (not in this repository)

**Protocol version (2023)**
- Pre-study analysis plan. Contained future-tense outcome specifications and hypotheses.
- Not included here; superseded by this results version.

**v1 analysis (2024)**
- First pass with HBT−255 HRV window (later corrected).
- Contained mixed-version results (some 255, some 270 baseline values in same document).

**v2–v3 manuscripts**
- Iterative corrections to methods text, figure captions, and table values.
- v4 is the current version included in this repository.
