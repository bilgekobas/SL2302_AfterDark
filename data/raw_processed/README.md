# data/raw_processed

CBT time-series data at 1-minute resolution, processed from the raw BodyCap capsule
recordings in `data/raw_source/cbt-raw/` via the alignment pipeline in
`data/raw_source/cbt-aligned/` and the master build script `code/00_preprocessing/00_build_cbt_master.py`.

---

## Files

| File | Rows | Description |
|------|------|-------------|
| `cbt_master.csv` | ~84,700 | Full dataset — all 16 participants, all sessions, all time segments |
| `insession_cbt_1min.csv` | ~18,000 | In-session segment only (HBT−330 to HBT−30) |
| `sleep_cbt_1min.csv` | ~22,000 | Sleep segment only (HBT+90 onwards, segment=sleep) |
| `transit_cbt_1min.csv` | ~6,000 | Transit segment only (HBT−30 to HBT+90) |

---

## Key columns — cbt_master.csv

| Column | Description |
|--------|-------------|
| `participant_id` | 101–116 |
| `scenario` | Photopic illuminance: 1, 10, 100, 1000 lx |
| `cbt` | Core body temperature (°C) |
| `minutes_from_HBT` | Time relative to habitual bedtime (HBT = session end + 30 min) |
| `segment` | `in_session`, `transit`, `sleep`, `post_wake` |
| `cbt_valid` | 1 = valid; 0 = out-of-physiological-range or artefact |
| `water_drop` | 1 = cold water ingestion artefact (detected automatically) |
| `overnight_concern` | QC flag: `none`, `early_wake_in_window`, `late_sleep_onset`, `nadir_before_window`, `short_overnight_coverage`, `high_insession_variability`, `post_wake_in_window` |
| `overnight_concern_reason` | Human-readable explanation of the flag |

---

## Overnight exclusions

Sessions with `overnight_concern` ≠ `none` are excluded from overnight LME models
(9 sessions total; 42 retained). Reasons:

| Flag | Sessions | Reason |
|------|----------|--------|
| `early_wake_in_window` | P106 all 4 | Habitual wake at HBT+360–420 min (diary confirmed) |
| `late_sleep_onset` | P103 / 1 lx, 10 lx | Sleep onset within overnight window |
| `nadir_before_window` | P102 / 10 lx, 100 lx | CBT nadir occurs before HBT+90 |
| `short_overnight_coverage` | P107 / 10 lx | < 60 min valid coverage in window |

Raw data (per-session BodyCap CSV files) are in `data/raw_source/cbt-raw/`.
Timestamp alignment details are in `data/raw_source/cbt-aligned/`.
