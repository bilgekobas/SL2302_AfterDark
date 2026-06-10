# data/analysis_datasets

Derived datasets used directly as inputs to the LME models and figures.
All files exclude P111 (melatonin non-responder) unless otherwise noted.
P112 melatonin labels are corrected before entry into these files.

---

## Files

| File | Rows | Description |
|------|------|-------------|
| `participants_metadata.csv` | 16 | Participant characteristics: age, sex, BMI, RMR, PSQI, MSF, LEBA subscores, session order per condition |
| `session_cbt_timing.csv` | 64 | Session start/end times and HBT per session (16 participants × 4 sessions) |
| `climate_data.csv` | 64 | Session-level environmental summary: operative temperature mean/SD, relative humidity mean/SD, CO₂ mean — used as context for thermal comfort analyses |
| `overnight_metrics.csv` | 42 | Overnight CBT summary metrics per session (9 sessions excluded on pre-specified physiological grounds; see `cbt_master.csv` overnight_concern column and Supp. Table S3) |
| `melatonin_session_metrics.csv` | 64 | Session-level melatonin metrics; all 16 participants including P111 |
| `skin_temp_session.csv` | 57 | Session-level neck, ankle, and distal-proximal gradient means (HBT−270 to HBT−90) |
| `hrv_insession_5min.csv` | 1,548 | 5-min HRV windows (RMSSD, SDNN, HR), HBT-aligned; 41 sessions across 15 participants |
| `hrv_session_metrics.csv` | 41 | Session-level HRV means derived from `hrv_insession_5min.csv` |
| `insession_surveys.csv` | 630 | Subjective outcomes per 30-min timepoint: TSV, TCV, TPV, KSS, NASA-TLX total, PVT metrics, operative temperature |
| `sleep_diary.csv` | ~320 | Post-session sleep diary (processed): bed time, sleep onset, quality, restedness |

---

## Key columns — overnight_metrics.csv

| Column | Description |
|--------|-------------|
| `slope_to_nadir_ws` | Linear slope from window start to CBT nadir (°C/h) — primary H8e outcome |
| `nadir_delta_ws` | Nadir depth from window-start baseline (°C) |
| `nadir_time_min` | Timing of nadir (min from HBT) |
| `cooling_onset_min` | First sustained 15-min declining period (min from HBT) |
| `auc_ws` | Negative area under ΔCBT curve (°C·h) |
| `mel_late_mean` | Late-session melatonin TP7–10 (pg/mL) |
| `log_mel_c` | log1p(mel_late_mean), grand-mean centred — melatonin covariate for LME |

---

## Key columns — hrv_insession_5min.csv

Analysis window: HBT−270 to HBT−90 · Baseline: HBT−270 to HBT−240 (first 30 min of window, matching CBT baseline exactly).

| Column | Description |
|--------|-------------|
| `rmssd_ms` | RMSSD per 5-min window (ms) |
| `sdnn_ms` | SDNN per 5-min window (ms) |
| `mean_hr_bpm` | Mean HR per 5-min window (bpm) |
| `valid_rr_fraction` | Fraction of valid RR intervals (threshold: ≥ 0.80) |
| `delta_hr` | Baseline-corrected HR |
| `delta_rmssd` | Baseline-corrected RMSSD |
| `delta_sdnn` | Baseline-corrected SDNN |
| `minutes_from_HBT` | Time anchor for all trajectory models |

---

## Relationships

```
data/raw_source/melatonin_raw_ria_results.xlsx
    → [01_melatonin_pipeline.py]
    → melatonin_session_metrics.csv

data/raw_processed/cbt_master.csv
    → [01_overnight_metrics.py]
    → overnight_metrics.csv

data/raw_source/ecg/CSV_from_EDF/
    → [01_hrv_pipeline.py]
    → hrv_insession_5min.csv
    → hrv_session_metrics.csv
```
