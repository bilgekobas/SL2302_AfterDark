# code/ecg_processing

Scripts for converting raw ABPMpro ECG recordings to analysis-ready HRV feature files.
Run these first if starting from raw EDF files.

## Pipeline order

1. `00_batch_convert_edf_to_csv_edfio.py` — batch converts EDF files to CSV using `edfio`
   (primary converter, handles ABPMpro format correctly)
2. `01_afterdark_ecg_hrv_scipy.py` — R-peak detection and HRV feature extraction
   (uses scipy.signal, no neurokit2 dependency)

## Legacy

- `xx_batch_convert_edf_to_csv_pyedflib.py` — earlier converter using `pyedflib`.
  Retained for reference. Superseded by the edfio version.

## Output structure

```
ECG_HR_HRV_features/
├── beat_level_rr_hr/        # Beat-level RR intervals and instantaneous HR
├── window_features_1min/    # 1-min HR windows
├── window_features_5min/    # 5-min HRV windows (RMSSD, SDNN, etc.) — main analysis input
└── processing_summary.csv   # Per-file processing log
```

The `window_features_5min/` directory is the input to `code/01_analyses/01_hrv_pipeline.py`.
