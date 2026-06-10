# data/raw_source

Source and instrument-level files — the direct outputs of sensors, assay labs,
and REDCap exports, before pipeline processing into `analysis_datasets/` or
`raw_processed/`.

---

## Top-level files

| File | Description |
|------|-------------|
| `melatonin_raw_ria_results.xlsx` | Raw radioimmunoassay results from Buhlmann Laboratories (648 samples). One row per sample: Participant ID, Sample Number, Sequential Number (TP1–10), Scenario, Melatonin pg/mL. **Contains uncorrected P112 labels** — the correction is applied in `01_melatonin_pipeline.py`. |
| `participants_metadata.csv` | Source participants file (identical to `analysis_datasets/participants_metadata.csv`; retained here for provenance). |
| `session_metadata.csv` | Full session metadata (64 rows × 62 cols): participant, session-id, device IDs for pill/iButton neck/ankle/ActTrust/ABPMpro, calibrated start timestamps for each device, saliva collection times (TP1–10), water intake per timepoint, notes, ignore flag. Primary input to `00_build_cbt_master.py` and `01_hrv_pipeline.py`. |

---

## cbt-raw/

Raw BodyCap e-Celsius capsule recordings, formatted and calibrated by the device software.
One CSV per session per participant (64 files: participants 101–116, sessions a–d).

**Naming convention:** `{participant_id}{session_letter}_BodyCap_formatted_cal.csv`  
Sessions a–d are ordered chronologically per participant (not necessarily by illuminance condition).
The session-to-scenario mapping is in `session_metadata.csv`.

> **Note on P101 and P113:** Files are matched to sessions by date, not by letter order,
> to correct a known ordering error in earlier metadata versions. This is handled
> automatically in `00_build_cbt_master.py`.

---

## cbt-aligned/

CBT timestamp alignment pipeline and outputs. Raw BodyCap capsule files sometimes contain
clock drift or offset errors. This subfolder contains the correction pipeline and its
diagnostic outputs.

| File | Description |
|------|-------------|
| `fix_allcbt_timestamps_by_ingestion_hour.py` | **Correction script.** Detects the capsule ingestion event (sharp temperature drop) in each file and shifts the timestamp axis by the detected hour offset. Outputs `01_AllCBT_cal_ingestion_hour_aligned.csv`. Run before `00_build_cbt_master.py`. |
| `01_AllCBT_cal_ingestion_hour_aligned.csv` | All 64 sessions concatenated with corrected timestamps. This is the input to `00_build_cbt_master.py`. |
| `cbt_hour_alignment_summary.csv` | Per-session summary: detected ingestion time, applied offset (hours), alignment confidence. |
| `cbt_ingestion_detection_and_hour_shift_by_session.csv` | Detailed per-session detection results. |
| `cbt_sessions_for_manual_review.csv` | Sessions flagged for manual inspection (ambiguous ingestion detection). |
| `timestamp_correction_hour_counts.csv` | Distribution of applied hour offsets across all sessions. |
| `alignment_residual_after_hour_shift.png` | QC plot: residual misalignment after correction. |
| `all_sessions_temperature_around_detected_ingestion.png` | QC plot: temperature profiles around detected ingestion events. |
| `timestamp_correction_hours_distribution.png` | Distribution plot of applied corrections. |
| `README.md` | Detailed documentation of the alignment method. |

---

## ecg/

ECG recordings from the ABPMpro ambulatory monitoring system.

### ecg/edf/
Raw ECG recordings in European Data Format (EDF). One file per session where recording
was available (67 files; some sessions missing due to device issues).

**Naming:** `{participant_id}{session_letter}_ABPMpro.edf`  
Exceptions: `108d_ABPMpro_1.edf` / `108d_ABPMpro_2.edf` (split recording), `108_ABPMpro.edf` (no session letter), `113a 09112923.edf` (timestamp in name), `115a.edf` / `116a.edf` / `116d.edf` (no suffix).

Convert to CSV using `code/ecg_processing/00_batch_convert_edf_to_csv_edfio.py`.

### ecg/CSV_from_EDF/
Individual CSV files that were converted from EDF exceed 100mb and removed from the repository. 
They can be reproduced locally with `code/ecg_processing/01_afterdark_ecg_hrv_scipy.py` (same 67 sessions + `conversion_summary.csv`).
Each CSV contains columns: `sample_index`, `time_s`, `ECG_I`, `ECG_II`, `ECG_III`.


> **18 sessions excluded from HRV analyses** due to implausible ABPMpro calibration
> timestamps (erroneous default device timestamps). The 18 affected sessions are identified
> by `01_hrv_pipeline.py` based on HBT offset plausibility checks (outside 240–480 min range).
> See Supplementary Note S3.

---

## environmental/

Continuous environmental monitoring across all study days.

| File | Rows | Description |
|------|------|-------------|
| `00_climate_raw.csv` | 88,624 | 1-min environmental sensor log. Columns: datetime, unix, globe temp (tg), dry-bulb temp (tdb), relative humidity (rh), CO₂, CO₂ sensor temp/rh, voltage. Covers full study period July–October 2023. |
| `00_acttrust_chair_raw.txt` | 89,232 | Raw ActTrust monitor export — armchair position. Semicolon-delimited, 1-sec resolution. Contains: temperature, orientation, PIM/TAT/ZCM activity metrics, full spectral light channels (LIGHT, AMB, RED, GREEN, BLUE, IR, UVA, UVB) in raw sensor units. |
| `00_acttrust_sofa_raw.txt` | 258,698 | Raw ActTrust monitor export — sofa position. Same format as chair file. |

The ActTrust files were processed and merged with session metadata to produce
`analysis_datasets/climate_data.csv` (session-level environmental summary) and
the light exposure data used in `insession_surveys.csv`.

---

## surveys/

REDCap exports and intermediate survey files. These data were collected during the
AfterDark sessions but are **not used in the current manuscript analyses**.
Retained for future work.

| File | Description |
|------|-------------|
| `daily_logs_food_caffeine_alcohol.csv` | REDCap compliance diary (1,120 rows). Food intake, caffeine (type, time, dose), alcohol units per study day. Participants logged on session days as compliance check. |
| `kss_panas_symptoms_raw_redcap.csv` | Full REDCap session survey export (655 rows). Contains everything in `insession_surveys.csv` **plus**: PANAS 10-item affect scale, 9 visual/physical symptom items, subjective light rating (1–7), and 3 detailed thermal state items. |
| `sleep_diary_raw_redcap.csv` | Sleep diary raw REDCap export (345 rows). Full version of `analysis_datasets/sleep_diary.csv` with additional fields: time into bed, time trying to sleep, naps the day before, medication, comments. |
| `surveys_pvt_thermal_intermediate.csv` | Intermediate merged survey + PVT dataset (640 rows). Contains the same outcomes as `insession_surveys.csv` plus MAS comfort/alertness scores and individual NASA-TLX subscale items (mental demand, temporal demand, success). |

**Unused measures summary:**

| Measure | Scale | Timepoints/session |
|---------|-------|-------------------|
| PANAS positive affect | 5 items, 1–5 | 10 |
| PANAS negative affect | 5 items, 1–5 | 10 |
| Visual symptoms (eye strain, headache, etc.) | 9 items, 1–5 | 10 |
| Subjective light rating | 1–7 | 10 |
| MAS comfort / alertness | Bipolar scale | 10 |
| NASA-TLX subscales (mental, temporal, success) | 0–100 | 10 |
| Sleep onset latency, awakenings, restedness | Various | 1 per night |
| Caffeine / alcohol compliance | Cups / units | Daily |
