# data/raw_source/cbt-aligned

CBT timestamp alignment pipeline. Raw BodyCap capsule recordings sometimes contain
systematic clock offsets (whole-hour errors) arising from timezone or device
initialisation issues. This subfolder contains the detection and correction pipeline
and all its diagnostic outputs.

---

## The problem

BodyCap capsules record temperature continuously but their internal clock may be offset
by a whole number of hours relative to local wall clock time. If uncorrected, the
CBT data will not align correctly to session times, and the HBT-relative time axis
used in all analyses will be wrong.

## The solution

The ingestion event — when the participant swallows the capsule — produces a characteristic
sharp temperature drop (the capsule cools from body temperature to ambient before equilibrating).
This event can be detected algorithmically and compared against the documented ingestion
time from `session_metadata.csv` to compute the required hour correction.

---

## Files

| File | Description |
|------|-------------|
| `fix_allcbt_timestamps_by_ingestion_hour.py` | **Main correction script.** Reads raw capsule CSVs from `../cbt-raw/`, detects ingestion events, computes hour offsets, applies corrections, writes aligned output. **Run before `code/00_preprocessing/00_build_cbt_master.py`.** |
| `01_AllCBT_cal_ingestion_hour_aligned.csv` | **Output.** All 64 sessions concatenated with corrected timestamps. Direct input to `00_build_cbt_master.py`. |
| `cbt_hour_alignment_summary.csv` | Per-session: participant, session, detected ingestion time, documented time, offset (hours), correction applied, confidence score. |
| `cbt_ingestion_detection_and_hour_shift_by_session.csv` | Detailed detection results per session. |
| `cbt_sessions_for_manual_review.csv` | Sessions where automated detection was ambiguous; manual decisions documented in Notes. |
| `timestamp_correction_hour_counts.csv` | Frequency distribution of applied offsets across all sessions. |
| `alignment_residual_after_hour_shift.png` | QC: residual misalignment (minutes) after correction. Should be near zero. |
| `all_sessions_temperature_around_detected_ingestion.png` | QC: temperature profiles ±2h around detected ingestion — visual consistency check. |
| `timestamp_correction_hours_distribution.png` | Bar chart of applied corrections by hour. |

---

## Pipeline position

```
data/raw_source/cbt-raw/  →  fix_allcbt_timestamps_by_ingestion_hour.py
                          →  01_AllCBT_cal_ingestion_hour_aligned.csv
                          →  code/00_preprocessing/00_build_cbt_master.py
                          →  data/raw_processed/cbt_master.csv
```
