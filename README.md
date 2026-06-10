# AfterDark 
## Evening illuminance shapes thermoregulatory preparation for sleep: a within-subjects study of core body temperature, peripheral vasodilation, melatonin, and cardiac autonomic activity 
**Authors:** Bilge Kobas, Amelie Reitmayer, Thomas Auer, Siobhan Rockcastle, and Manuel Spitschan 
**GitHub contributors:** [@bilgekobas](https://github.com/bilgekobas), [@AmelieKath](https://github.com/AmelieKath), [@spitschan](https://github.com/spitschan)

---

## Overview

This repository contains all processed datasets, analysis code, and figures for the AfterDark study — a within-subjects thermophysiology experiment investigating how evening illuminance intensity shapes core body temperature (CBT), melatonin secretion, skin temperature, and cardiac autonomic activity across the full evening-to-overnight cycle.

**Design:** Within-subjects repeated-measures crossover · n=16 enrolled · n=15 primary sample  
**Conditions:** 1, 10, 100, 1000 lx photopic (~1, 10, 70, 595 lx melanopic EDI; CIE S 026:2018)  
**Sessions:** Four 5-hour evening sessions per participant, anchored to habitual bedtime (HBT)  
**Measurements:** Continuous ingestible capsule CBT · skin temperature (iButton) · salivary melatonin (10 TP/session) · ECG/HRV (ABPMpro) · ActTrust light/actigraphy · environmental sensors · subjective scales  
**Overnight:** CBT monitoring continued into home sleep environment (HBT+90 to HBT+450 min)  
**Setting:** SenseLab, TUM Munich · July–October 2023

**Companion paper:** Reitmeyer et al. (2025) — Non-linear effects of evening light on cognitive performance (same dataset, same sessions)
https://www.biorxiv.org/content/10.1101/2025.03.16.643585v1

## Overview 
This repository contains the processed datasets, analysis code, and figures for the **AfterDark** study, a within-subjects thermophysiology experiment investigating how evening illuminance intensity shapes core body temperature (CBT), peripheral skin temperature, melatonin secretion, and cardiac autonomic activity across the evening-to-overnight cycle. 

**Design:** Within-subjects repeated-measures crossover · n = 16 enrolled · n = 15 primary analytical sample 
**Conditions:** 1, 10, 100, and 1000 lx photopic illuminance, corresponding approximately to 1, 10, 70, and 595 lx melanopic EDI according to CIE S 026:2018 
**Sessions:** Four 5-hour evening laboratory sessions per participant, anchored to habitual bedtime (HBT) 
**Measurements:** Continuous ingestible-capsule CBT · skin temperature via iButton sensors · salivary melatonin at 10 time points per session · ECG/HRV via ABPMpro · ActTrust light exposure and actigraphy · environmental sensors · subjective scales 
**Overnight monitoring:** CBT monitoring continued in the home sleep environment from HBT + 90 min to HBT + 450 min 
**Setting:** SenseLab, Technical University of Munich, Munich, Germany · July–October 2023 
**Companion paper:** Reitmayer et al. (2025), *Non-linear effects of evening light on cognitive performance*, uses the same dataset and experimental sessions. 
Preprint: [https://www.biorxiv.org/content/10.1101/2025.03.16.643585v1](https://www.biorxiv.org/content/10.1101/2025.03.16.643585v1) 
Companion repository: [tscnlab/ReitmayerEtAl_bioRxiv_2025](https://github.com/tscnlab/ReitmayerEtAl_bioRxiv_2025)
---

## Repository structure

```
AfterDark/
├── README.md
├── CHANGELOG.md
├── requirements.txt
├── .gitignore
│
├── code/
│   ├── 00_preprocessing/
│   │   └── 00_build_cbt_master.py          # CBT pipeline: raw files → master dataset
│   ├── 01_analyses/
│   │   ├── 01_melatonin_pipeline.py        # Melatonin processing, P112 correction
│   │   ├── 01_hrv_pipeline.py              # ECG alignment, HBT anchoring, baseline correction
│   │   ├── 01_overnight_metrics.py         # Overnight CBT summary metrics
│   │   └── 01_lme_analyses.py              # All primary and exploratory LME models
│   ├── 02_plots/
│   │   ├── 02_figures.py                   # All manuscript figures (PNG + vector PDF)
│   │   └── 02_dissertation_figure.py       # Dissertation temporal footprint figure
│   └── ecg_processing/
│       ├── 00_batch_convert_edf_to_csv_edfio.py    # EDF → CSV (primary)
│       ├── 01_afterdark_ecg_hrv_scipy.py            # Beat detection + HRV features
│       ├── xx_batch_convert_edf_to_csv_pyedflib.py # EDF → CSV (legacy)
│       └── README.md
│
├── data/
│   ├── analysis_datasets/                  # Derived datasets used in LME models
│   │   ├── participants_metadata.csv
│   │   ├── session_cbt_timing.csv
│   │   ├── climate_data.csv
│   │   ├── overnight_metrics.csv
│   │   ├── melatonin_session_metrics.csv
│   │   ├── skin_temp_session.csv
│   │   ├── hrv_insession_5min.csv
│   │   ├── hrv_session_metrics.csv
│   │   ├── insession_surveys.csv
│   │   ├── sleep_diary.csv
│   │   └── README.md
│   │
│   ├── raw_processed/                      # CBT at 1-min resolution
│   │   ├── cbt_master.csv
│   │   ├── insession_cbt_1min.csv
│   │   ├── sleep_cbt_1min.csv
│   │   ├── transit_cbt_1min.csv
│   │   └── README.md
│   │
│   ├── qc/                                 # Quality control datasets
│   │   ├── qc_correlation_matrix_data.csv
│   │   ├── qc_melatonin_raw_timecourse.csv
│   │   ├── qc_melatonin_cbt_combined.csv
│   │   └── README.md
│   │
│   └── raw_source/                         # Source and instrument-level files
│       ├── melatonin_raw_ria_results.xlsx
│       ├── participants_metadata.csv
│       ├── session_metadata.csv
│       ├── README.md
│       ├── cbt-raw/        {101-116}{a-d}_BodyCap_formatted_cal.csv  (64 files)
│       ├── cbt-aligned/    CBT timestamp alignment pipeline + outputs
│       ├── ecg/
│       │   ├── edf/          {101-116}{a-d}_ABPMpro.edf  (67 files)
│       │   └── CSV_from_EDF/ {101-116}{a-d}_ABPMpro.csv  (1 file - see README in the relative folder)
│       ├── environmental/
│       │   ├── 00_climate_raw.csv
│       │   ├── 00_acttrust_chair_raw.txt
│       │   └── 00_acttrust_sofa_raw.txt
│       └── surveys/
│           ├── daily_logs_food_caffeine_alcohol.csv
│           ├── kss_panas_symptoms_raw_redcap.csv
│           ├── sleep_diary_raw_redcap.csv
│           └── surveys_pvt_thermal_intermediate.csv
│
└── figures/
    ├── manuscript/    12 figures × PNG + PDF (24 files)
    └── qc/            cbt_P{101-116}.png (16 files)
```

---

## Running the analyses

```bash
# 1. Align CBT timestamps (if starting from raw capsule files)
python data/raw_source/cbt-aligned/fix_allcbt_timestamps_by_ingestion_hour.py

# 2. Build CBT master dataset
python code/00_preprocessing/00_build_cbt_master.py

# 3. ECG processing (if starting from raw EDF files)
python code/ecg_processing/00_batch_convert_edf_to_csv_edfio.py
python code/ecg_processing/01_afterdark_ecg_hrv_scipy.py

# 4. Analysis pipelines (run in order)
python code/01_analyses/01_melatonin_pipeline.py
python code/01_analyses/01_hrv_pipeline.py
python code/01_analyses/01_overnight_metrics.py
python code/01_analyses/01_lme_analyses.py

# 5. Generate figures
python code/02_plots/02_figures.py
python code/02_plots/02_dissertation_figure.py
```

**Dependencies:** see `requirements.txt` · **Python:** 3.10+

---

## Key analysis decisions

### Primary sample
n=15 (P111 excluded a priori: absent melatonin secretion, max 0.8 pg/mL vs group mean 13.4 pg/mL under 1 lx).

### Time reference
All time expressed as **minutes from habitual bedtime (HBT)** = session end + 30 min.

| Window | Range (min from HBT) | Notes |
|--------|----------------------|-------|
| In-session analysis | −270 to −90 | First hour post-meal and last 30 min excluded |
| In-session baseline | −270 to −240 | First 30 min of analysis window |
| Overnight analysis | +90 to +450 | 90-min transit exclusion |
| Overnight baseline | +90 to +120 | Window-start baseline |
| HRV analysis | −270 to −90 | Identical to CBT window |
| HRV baseline | −270 to −240 | Identical to CBT baseline |

> **HRV window note:** An earlier version used HBT−255 to HBT−90 (first 15 min clipped). This was incorrect — participants are seated from HBT−330 and fully settled before HBT−270. See `CHANGELOG.md`.

### Statistical models
LME · REML · `statsmodels` v0.14 · random intercept per participant · scenario as categorical factor (reference: 1 lx) · session order (centred at 2.5) · sex as fixed covariates.

### Effect sizes
Within-subjects Cohen's d: mean within-person difference ÷ SD of differences.

---

## Data quality notes

| Issue | Fix |
|-------|-----|
| P111: absent melatonin (non-responder) | Excluded from all primary analyses |
| P112: melatonin tube swap (10 lx / 100 lx) | Corrected in `01_melatonin_pipeline.py`; Supp. Note S1 |
| P101/P113: CBT file ordering | Matched by session date in `00_build_cbt_master.py` |
| CBT timestamp misalignment | Hour-level correction in `data/raw_source/cbt-aligned/` |
| 9 overnight sessions excluded | `overnight_concern` flag in `cbt_master.csv`; Supp. Table S3 |
| 18 ECG sessions excluded | Corrupt ABPMpro timestamps; handled in `01_hrv_pipeline.py` |

---

## Measured but not used in current analyses

Retained in `data/raw_source/surveys/`:

| Dataset | Content |
|---------|---------|
| PANAS | Positive + negative affect, 10 items × 10 TP/session |
| Visual symptoms | 9 items (eye strain, headache, etc.) × 10 TP/session |
| Light rating | Subjective light perception 1–7 × 10 TP/session |
| MAS comfort/alertness | Mood and Alertness Scale × 10 TP/session |
| NASA-TLX subscales | Mental, temporal, success × 10 TP/session |
| Sleep diary detail | Latency, awakenings, quality, restedness |
| Daily compliance logs | Food, caffeine, alcohol on study days |

---

## Colour palette

| Condition | Hex | Description |
|-----------|-----|-------------|
| 1 lx | `#1C2951` | Dark navy |
| 10 lx | `#5B8DB8` | Steel blue |
| 100 lx | `#E8A838` | Amber |
| 1000 lx | `#D64E2A` | Coral red |

---

## Citation

> Kobas B. Evening illuminance shapes thermoregulatory preparation for sleep: a within-subjects study of core body temperature, melatonin, and cardiac autonomic activity. *Scientific Reports* (under review, 2026).

---

## Contact

Bilge Kobas · bilge.kobas@tum.de · SenseLab · TUM Munich

## Licence

Code: MIT · Data: CC BY 4.0
