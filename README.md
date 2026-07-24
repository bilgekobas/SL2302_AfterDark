# AfterDark: Evening illuminance and thermoregulatory preparation for sleep

**SenseLab, Chair of Building Technology and Climate Responsive Design**  
**TUM School of Engineering and Design, Technical University of Munich**  
Bilge Kobas · 2023–2026

---

## Overview

This repository contains all processed datasets, analysis code, and figures for the AfterDark study, which investigated how evening illuminance intensity shapes thermoregulatory preparation for sleep across the full evening-to-overnight cycle.

**Study design:** Within-subjects repeated-measures crossover (n=16 enrolled; n=15 primary sample).  
**Four conditions:** 1, 10, 100, and 1000 lx photopic (~1, 10, 70, 595 lx melanopic EDI; CIE S 026:2018).  
**Sessions:** Four 5-hour evening sessions per participant, anchored to individual habitual bedtime (HBT).  
**Measurements:** Continuous ingestible capsule CBT (BodyCap e-Celsius), skin temperature (iButton DS1922L), salivary melatonin (10 timepoints/session), ECG/HRV (ABPMpro), subjective outcomes (TSV, KSS, PVT, n-back).  
**CBT monitoring:** Continued overnight in participants' home environment.  
**Setting:** SenseLab, TUM, Munich, Germany. Sessions: July–October 2023.

**Companion paper:** Reitmeyer et al. (2025) — non-linear effects of evening light on cognitive performance (same dataset).

---

## Manuscript

The manuscript is available in `manuscript/`:

| File | Description |
|------|-------------|
| `AfterDark_Manuscript_v2.docx` | Full manuscript (title, abstract, intro, methods, results, discussion, references) |
| `AfterDark_Supplementary_v2.docx` | Supplementary materials (notes S1–S3, tables S1–S7, figures S1–S2) |

**Target journal:** Scientific Reports  
**Preprint:** [link to be added on submission]

---

## Repository structure

```
afterdark/
├── README.md
├── data/
│   ├── raw_processed/          # CBT data: processed from raw capsule recordings
│   │   ├── cbt_master.csv          # Full dataset, all 16 participants, all sessions
│   │   ├── insession_cbt_1min.csv  # In-session segment only
│   │   ├── sleep_cbt_1min.csv      # Sleep segment only
│   │   └── transit_cbt_1min.csv    # Transit (home travel) segment only
│   │
│   ├── analysis_datasets/      # Derived datasets used in LME models
│   │   ├── participants.csv            # Participant characteristics (n=16)
│   │   ├── session_cbt_timing.csv      # Session start/end times and HBT per session
│   │   ├── overnight_metrics.csv       # Per-session overnight CBT summary metrics
│   │   ├── melatonin_session_metrics.csv # Per-session melatonin metrics
│   │   ├── skin_temp_session.csv       # Session-level skin temperature means
│   │   ├── hrv_insession_5min.csv      # 5-min HRV windows, HBT-aligned (exploratory)
│   │   ├── hrv_session_metrics.csv     # Session-level HRV means (exploratory)
│   │   ├── insession_surveys.csv       # Subjective outcomes (TSV, KSS, PVT, n-back)
│   │   ├── sleep_diary.csv             # Post-session sleep diary data
│   │   └── all_results_table.csv       # Compiled LME model results
│   │
│   └── qc/                     # Quality control datasets
│       ├── melatonin_raw_timecourse.csv  # Raw melatonin per timepoint
│       ├── melatonin_cbt_combined.csv    # Merged melatonin + overnight CBT metrics
│       └── correlation_matrix_data.csv   # Pooled and within-person correlation data
│
├── code/
│   ├── 01_build_cbt_master.py      # CBT pipeline: raw → master dataset
│   ├── 02_melatonin_pipeline.py    # Melatonin processing and QC
│   ├── 03_hrv_pipeline.py          # ECG/HRV alignment and baseline correction
│   ├── 04_overnight_metrics.py     # Overnight CBT summary metrics
│   ├── 05_lme_analyses.py          # All primary and exploratory LME models
│   └── 06_figures.py               # All manuscript and QC figures
│
├── figures/
│   ├── manuscript/             # All figures as they appear in the manuscript
│   │   ├── fig1_insession_cbt.png
│   │   ├── fig2_skin_temperature.png
│   │   ├── fig3_overnight_cbt.png
│   │   ├── fig4_overnight_metrics.png
│   │   ├── fig5_melatonin_mechanism.png
│   │   ├── fig6_full_profile.png
│   │   ├── fig7_melatonin_cbt.png
│   │   └── fig_hr_hrv.png
│   │
│   └── qc/                     # Per-participant CBT quality check plots
│       └── cbt_P{pid}.png      # One plot per participant, all four conditions
│
└── manuscript/
    ├── AfterDark_Manuscript_v2.docx
    └── AfterDark_Supplementary_v2.docx
```

---

## Data dictionary

### `data/raw_processed/cbt_master.csv` (84,705 rows × 18 columns)

The master CBT dataset. All 16 participants, all 64 sessions (4 participants × 4 sessions = 64, minus some recording gaps), at 1-minute resolution.

| Column | Type | Description |
|--------|------|-------------|
| `participant_id` | int | Participant ID (101–116) |
| `session` | str | Session letter (a/b/c/d), ordered by date |
| `scenario` | int | Photopic illuminance: 1, 10, 100, or 1000 lx |
| `log10_lux` | float | log10(scenario) |
| `session_order` | int | 1–4; session order for this participant |
| `session_date` | str | Calendar date of session (YYYY-MM-DD) |
| `datetime` | str | Local wall clock datetime of measurement |
| `cbt` | float | Core body temperature (°C) |
| `cbt_valid` | int | 1 = valid; 0 = out-of-physiological-range or artefact |
| `water_drop` | int | 1 = water-drop artefact (cold ingestion); 0 = clean |
| `segment` | str | `in_session`, `transit`, `sleep`, `post_wake` |
| `minutes_from_session_start` | float | Minutes from session start (session_start = 0) |
| `minutes_from_session_end` | float | Minutes from session end (session_end = 0) |
| `minutes_from_HBT` | float | Minutes from habitual bedtime (HBT = 0). Session = HBT−330 to HBT−30; analysis window (in-session) = HBT−270 to HBT−90; overnight = HBT+90 to HBT+450 |
| `sleep_window_source` | str | Source used to estimate sleep window timing |
| `minutes_from_sleep_onset` | float | Minutes from estimated sleep onset |
| `overnight_concern` | str | QC flag: `none`, `early_wake_in_window`, `late_sleep_onset`, `nadir_before_window`, `short_overnight_coverage`, `high_insession_variability`, `post_wake_in_window` |
| `overnight_concern_reason` | str | Human-readable explanation of flag |

**`overnight_concern` flags — sessions excluded from overnight analyses:**

| Flag | Sessions | Reason |
|------|----------|--------|
| `early_wake_in_window` | P106 all 4 | Habitual wake at HBT+360–420 min; diary confirmed |
| `late_sleep_onset` | P103 / 1 lx, 10 lx | Sleep onset at HBT+90–180 min; pre-sleep wakefulness in window |
| `nadir_before_window` | P102 / 10 lx, 100 lx | CBT nadir occurs before window opens at HBT+90 |
| `short_overnight_coverage` | P107 / 10 lx | < 60 min valid coverage in window |
| `high_insession_variability` | P114/1 lx, P115/1000 lx | Within-session SD > 0.35°C (IQR×2 outlier); **retained** |
| `post_wake_in_window` | P113/1 lx, P115/1 lx & 100 lx | Post-wake segment within analysis window |

Primary overnight analysis: **n=42 sessions** (9 excluded).

---

### `data/analysis_datasets/overnight_metrics.csv` (42 rows × 16 columns)

Per-session overnight CBT summary metrics. **Primary analysis dataset** for H8e, H8f, and melatonin covariate analyses. Excludes the 9 flagged sessions.

| Column | Description |
|--------|-------------|
| `participant_id`, `scenario` | Session identifiers |
| `session_order_c` | Session order centred at 2.5 |
| `sex_bin` | 0 = female, 1 = male |
| `scen_10`, `scen_100`, `scen_1k` | Binary contrasts (reference = 1 lx) |
| `nadir_cbt` | Absolute CBT minimum in window (°C) |
| `nadir_delta_ws` | Nadir depth from window-start baseline (°C) |
| `nadir_time_min` | Timing of nadir (min from HBT) |
| `slope_to_nadir_ws` | Linear slope, window start to nadir (°C/h) — **primary H8e outcome** |
| `cooling_onset_min` | First sustained 15-min declining period (min from HBT) |
| `auc_ws` | Negative area under ΔCBT curve (°C·h) |
| `mel_late_mean` | Mean late-session melatonin, TP7–10 (pg/mL) |
| `mel_suppression_pct` | Melatonin suppression vs own 1 lx (%) |
| `log_mel_c` | log1p(mel_late_mean), grand-mean centred — **melatonin covariate** |

---

### `data/analysis_datasets/melatonin_session_metrics.csv` (64 rows × 10 columns)

All 16 participants × 4 scenarios. Includes P111 (non-responder) and P112 (corrected).

| Column | Description |
|--------|-------------|
| `mel_late_mean` | Mean of TP7–10 (HBT−120 to HBT−30 min) — **primary predictor** |
| `mel_last` | TP10 value (HBT−30 min; end of session) |
| `mel_auc` | Area under curve across TP1–10 |
| `mel_late_1lx` | Person's own 1 lx mel_late_mean (for within-person normalisation) |
| `mel_suppression_pct` | (1 − mel_late_mean / mel_late_1lx) × 100 |
| `log_mel_late` | log1p(mel_late_mean) |
| `log_mel_late_c` | log_mel_late centred at grand mean within primary sample (excl. P111) |

**P112 correction:** Melatonin labels for 10 lx and 100 lx sessions were transposed (physical tube swap in laboratory). Labels were corrected before computing these metrics. CBT data for P112 are unaffected. See Supplementary Note S1.

---

### `data/analysis_datasets/hrv_insession_5min.csv` (1,548 rows × 22 columns)

5-minute windowed HRV features, HBT-aligned, in-session analysis window (HBT−255 to HBT−90 min). **41 sessions across 15 participants** (18 excluded due to corrupt ECG timestamps; see Supplementary Note S3).

Key columns: `mean_hr_bpm`, `rmssd_ms`, `sdnn_ms`, `mean_rr_ms`, `valid_rr_fraction`, `n_rr_valid`, `minutes_from_HBT`.

**All HRV analyses are pre-specified as exploratory** (ECG coverage: in-session only; no overnight data).

---

### `data/analysis_datasets/participants.csv` (16 rows × 30 columns)

One row per participant. Key columns: `participant_id`, `age`, `sex`, `height_cm`, `weight_kg`, `bmi`, `muscle_pct`, `fat_pct`, `rmr_kcal`, `msf` (Munich Social Jetlag), `psqi_global`, `order_1lx/10lx/100lx/1000lx` (session order for each condition). Light exposure behaviour index (LEBA) sub-scores also included.

**Primary sample:** n=15 (P111 excluded from all primary analyses; melatonin non-responder, max 0.8 pg/mL under 1 lx vs group mean 13.4 pg/mL).

---

## Analysis pipeline

Scripts should be run in order from the `code/` directory, with `raw_data/` pointing to the original raw data files (not included in this repository; available from corresponding author on request):

```bash
python 01_build_cbt_master.py      # ~5 min
python 02_melatonin_pipeline.py    # ~1 min
python 03_hrv_pipeline.py          # ~5 min
python 04_overnight_metrics.py     # ~2 min
python 05_lme_analyses.py          # ~10 min
python 06_figures.py               # ~5 min
```

**Dependencies:**
```
python >= 3.10
pandas >= 2.0
numpy >= 1.24
scipy >= 1.10
statsmodels >= 0.14
matplotlib >= 3.7
openpyxl >= 3.1
```

Install with:
```bash
pip install pandas numpy scipy statsmodels matplotlib openpyxl
```

---

## Key analysis decisions

### Primary sample
**n=15** (P111 excluded). P111 showed absent melatonin secretion across all four conditions (max TP10 = 0.8 pg/mL vs group mean 13.4 pg/mL), indicating a non-functional photoperiodic melatonin response incompatible with the study mechanism.

### Time reference
All time variables are expressed as **minutes from habitual bedtime (HBT)**, defined as session end + 30 minutes. This anchors analyses to individual circadian timing rather than clock time.

**Key windows:**
- In-session analysis: HBT−270 to HBT−90 min (3 h; first hour post-meal and last hour pre-HBT excluded)
- Overnight analysis: HBT+90 to HBT+450 min (6 h; 90-min transit exclusion)
- Overnight baseline: HBT+90 to HBT+120 min (window-start; primary baseline)
- HRV analysis: HBT−255 to HBT−90 min; baseline HBT−255 to HBT−240 min (first 15 min excluded)

### Statistical models
All models use **linear mixed-effects models** (LME; REML; statsmodels) with:
- Random intercept per participant
- Scenario as categorical factor (reference: 1 lx)
- Session order (centred at 2.5) and sex as fixed covariates
- Trajectory models: scenario × time_c interactions; time_c = minutes_from_HBT mean-centred within window

Melatonin covariate models replace the categorical scenario factor with `log_mel_c` (log1p, grand-mean centred). These test whether individual melatonin level predicts the **shape** of the overnight CBT trajectory rather than its session-level summary — the melatonin effect operates through the continuous time-varying overnight profile, not through session-averaged metrics (see Supplementary Table S4 for within-person correlation structure).

### Effect sizes
Within-subjects Cohen's d is reported for session-level outcomes: mean within-person difference divided by SD of those differences. Appropriate for crossover designs; not comparable to between-subjects d.

---

## Data quality notes

### CBT
- Water-drop artefacts (cold water provided every 30 min): automated flag (>0.5°C drop, recovery within 10 min). Flagged rows: `water_drop=1`.
- Out-of-range rows: `cbt_valid=0`.
- All overnight quality flags documented in `overnight_concern` column of `cbt_master.csv`.
- P101 and P113: CBT files matched to sessions by date, not filename letter order (corrects known ordering error in v3 session metadata).

### Melatonin
- P112 tube swap: 10 lx/100 lx labels corrected. Full documentation: Supplementary Note S1.
- P111 retained in `melatonin_session_metrics.csv` but excluded from all primary analyses.

### ECG/HRV
- 18 of 60 session-files excluded due to implausible ABPMpro calibration timestamps.
- ECG coverage: in-session only (does not extend to overnight period).
- Missingness not associated with overnight CBT metric differences (all MW p>0.25; Supplementary Table S5).
- ICC for RMSSD = 0.90; SDNN = 0.93 — between-person variance dominates; random intercept and within-person baseline correction essential.

---

## Figures

### Manuscript figures (`figures/manuscript/`)

| Figure | Content |
|--------|---------|
| `fig1_insession_cbt.png` | (a) In-session ΔCBT trajectory by scenario + (b) session-level boxplot with Cohen's d |
| `fig2_skin_temperature.png` | Session-level neck temp, ankle temp, distal-proximal gradient |
| `fig3_overnight_cbt.png` | (a) Overnight ΔCBT trajectory + (b) session-level boxplot |
| `fig4_overnight_metrics.png` | Slope to nadir, nadir depth, cooling onset |
| `fig5_melatonin_mechanism.png` | Overnight ΔCBT by melatonin tertile (individual + group traces) |
| `fig6_full_profile.png` | Full HBT−5.5h to HBT+7.5h profile: CBT (solid) + melatonin (dotted) |
| `fig7_melatonin_cbt.png` | Within-person scatter (melatonin vs CBT metrics) + melatonin trajectory |
| `fig_hr_hrv.png` | Exploratory: ΔHR, ΔRMSSD, ΔSDNN trajectories, boxplots, melatonin tertiles |

**Colour palette (luminance gradient):**
- 1 lx: `#1C2951` (dark navy)
- 10 lx: `#5B8DB8` (steel blue)
- 100 lx: `#E8A838` (amber)
- 1000 lx: `#D64E2A` (coral red)

### QC figures (`figures/qc/`)
Per-participant CBT quality check plots (`cbt_P{pid}.png`), showing all four conditions with flagged rows highlighted. Analysis windows shaded.

---

## Reproducibility notes

The analysis datasets in `data/` are the cleaned, corrected, and flagged versions of the raw data. All corrections (P112 melatonin labels, P101/P113 file ordering) are documented in `code/01_build_cbt_master.py` and `code/02_melatonin_pipeline.py` and in the manuscript supplementary materials.

Raw data files (raw BodyCap CSV files, raw melatonin RIA results, raw ABPMpro ECG files) are not included in this repository due to participant privacy considerations. Processed datasets provided here are fully sufficient to reproduce all figures and statistical analyses reported in the manuscript. Raw data are available from the corresponding author on reasonable request and subject to institutional ethics agreement.


---

## Contact

Bilge Kobas · bilge.kobas@tum.de  
SenseLab, Chair of Building Technology and Climate Responsive Design  
TUM School of Engineering and Design, Technical University of Munich  
[senseLab website / lab page URL]

---

## Licence

Code: MIT Licence  
Data: CC BY 4.0 (attribution required; no patient-identifiable information included)
