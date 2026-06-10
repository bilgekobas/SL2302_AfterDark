import zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BASE = Path('/mnt/data')
RAW_PATH = BASE / '01_AllCBT_cal.csv'
META_PATH = BASE / '00_SessionMeta_v3.csv'
OUTDIR = BASE / 'afterdark_allcbt_ingestion_hour_aligned'
OUTDIR.mkdir(exist_ok=True)


def normalize_session_id(s):
    s = str(s).strip()
    return s[1:] if s.startswith('P') else s


def parse_meta_datetime(s):
    return pd.to_datetime(s, errors='coerce', dayfirst=True)

raw = pd.read_csv(RAW_PATH)
meta = pd.read_csv(META_PATH)
raw['session_id_norm'] = raw['session-id'].map(normalize_session_id)
meta['session_id_norm'] = meta['session-id'].map(normalize_session_id)
meta['CBT_start_cal_dt'] = parse_meta_datetime(meta['CBT_start_cal'])
meta['datetime_start_dt'] = pd.to_datetime(meta['datetime-start'], errors='coerce', utc=True).dt.tz_convert('Europe/Berlin').dt.tz_localize(None)
meta['datetime_end_dt'] = parse_meta_datetime(meta['datetime-end'])
meta_s = meta[['participant','session-id','session_id_norm','scenario','session','location','ignore',
               'CBT_start','CBT_start_cal','CBT_start_cal_dt','datetime-start','datetime_start_dt','datetime-end','datetime_end_dt']].copy()

# Parse raw date/time. The raw CBT export is month-first: e.g. 7/31/2023 and 08-07-23 both mean Aug/Jul-style month-first.
dt_str = raw['date'].astype(str).str.strip() + ' ' + raw['time'].astype(str).str.strip()
slash = raw['date'].astype(str).str.contains('/', regex=False)
hyphen = raw['date'].astype(str).str.contains('-', regex=False)
raw['raw_datetime_local'] = pd.NaT
raw.loc[slash, 'raw_datetime_local'] = pd.to_datetime(dt_str[slash], errors='coerce', format='%m/%d/%Y %H:%M:%S')
# rows without seconds need a second pass
miss = slash & raw['raw_datetime_local'].isna()
raw.loc[miss, 'raw_datetime_local'] = pd.to_datetime(dt_str[miss], errors='coerce', format='%m/%d/%Y %H:%M')
raw.loc[hyphen, 'raw_datetime_local'] = pd.to_datetime(dt_str[hyphen], errors='coerce', format='%m-%d-%y %H:%M:%S')
miss = hyphen & raw['raw_datetime_local'].isna()
raw.loc[miss, 'raw_datetime_local'] = pd.to_datetime(dt_str[miss], errors='coerce', format='%m-%d-%y %H:%M')
miss = hyphen & raw['raw_datetime_local'].isna()
raw.loc[miss, 'raw_datetime_local'] = pd.to_datetime(dt_str[miss], errors='coerce', format='%m-%d-%Y %H:%M:%S')
miss = hyphen & raw['raw_datetime_local'].isna()
raw.loc[miss, 'raw_datetime_local'] = pd.to_datetime(dt_str[miss], errors='coerce', format='%m-%d-%Y %H:%M')
raw['raw_date_parse_used'] = np.where(slash, 'month_first_slash', np.where(hyphen, 'month_first_hyphen', 'unknown'))
raw['row_index_in_session'] = raw.groupby('session_id_norm').cumcount()
raw = raw.merge(meta_s[['session_id_norm','CBT_start_cal_dt']], on='session_id_norm', how='left')

# Detect ingestion per session.
rows=[]
for sid, d in raw.sort_values(['session_id_norm','raw_datetime_local','row_index_in_session']).groupby('session_id_norm', sort=False):
    d=d.sort_values(['raw_datetime_local','row_index_in_session']).copy()
    flag_mask=d['ingested'].fillna(0).astype(float).ge(1)
    if flag_mask.any():
        first_idx=flag_mask[flag_mask].index[0]
        flag_time=d.loc[first_idx,'raw_datetime_local']; flag_cbt=d.loc[first_idx,'cbt']; flag_row=d.loc[first_idx,'row_index_in_session']
    else:
        flag_time=pd.NaT; flag_cbt=np.nan; flag_row=np.nan
    # transition validation
    temp_time=pd.NaT; temp_cbt=np.nan; temp_row=np.nan
    cbt=d['cbt'].astype(float).to_numpy(); times=d['raw_datetime_local'].to_numpy(); rowix=d['row_index_in_session'].to_numpy()
    for i in range(1,len(d)):
        prior=cbt[max(0,i-10):i]
        prior=prior[np.isfinite(prior)]
        if len(prior)==0: continue
        if np.isfinite(cbt[i]) and cbt[i]>=35 and np.nanmin(prior)<=32:
            temp_time=pd.Timestamp(times[i]); temp_cbt=cbt[i]; temp_row=int(rowix[i]); break
    ingestion = flag_time if pd.notna(flag_time) else temp_time
    rows.append({'session_id_norm':sid,'n_rows':len(d),'raw_first_timestamp':d['raw_datetime_local'].min(),
                 'raw_last_timestamp':d['raw_datetime_local'].max(),'raw_date_parse_used':d['raw_date_parse_used'].iloc[0],
                 'detected_ingestion_raw':ingestion,'detected_ingestion_method':'first_ingested_flag' if pd.notna(flag_time) else 'temperature_transition',
                 'flag_ingestion_raw':flag_time,'flag_ingestion_cbt':flag_cbt,'flag_ingestion_row':flag_row,
                 'temp_transition_raw':temp_time,'temp_transition_cbt':temp_cbt,'temp_transition_row':temp_row})
ing=pd.DataFrame(rows)

check=ing.merge(meta_s,on='session_id_norm',how='left')
check['exact_diff_min_CBT_start_cal_minus_detected']=(check['CBT_start_cal_dt']-check['detected_ingestion_raw']).dt.total_seconds()/60
# integer-hour correction only
check['timestamp_correction_hours']=np.round(check['exact_diff_min_CBT_start_cal_minus_detected']/60)
check.loc[check['exact_diff_min_CBT_start_cal_minus_detected'].isna(),'timestamp_correction_hours']=np.nan
check['timestamp_correction_min']=check['timestamp_correction_hours']*60
check['corrected_ingestion_timestamp']=check['detected_ingestion_raw']+pd.to_timedelta(check['timestamp_correction_min'],unit='m')
check['alignment_residual_min_after_hour_shift']=(check['corrected_ingestion_timestamp']-check['CBT_start_cal_dt']).dt.total_seconds()/60
check['first_to_ingestion_min_raw']=(check['detected_ingestion_raw']-check['raw_first_timestamp']).dt.total_seconds()/60
check['flag_vs_temp_transition_min']=(check['flag_ingestion_raw']-check['temp_transition_raw']).dt.total_seconds()/60
check['review_flag']=(check['detected_ingestion_raw'].isna() | check['CBT_start_cal_dt'].isna() | check['alignment_residual_min_after_hour_shift'].abs().gt(20) | check['flag_vs_temp_transition_min'].abs().gt(10))

corrections=check[['session_id_norm','timestamp_correction_hours','timestamp_correction_min','detected_ingestion_raw','corrected_ingestion_timestamp','CBT_start_cal_dt','alignment_residual_min_after_hour_shift','first_to_ingestion_min_raw','review_flag']].rename(columns={'CBT_start_cal_dt':'CBT_start_cal_dt_meta'})
corrected=raw.merge(corrections,on='session_id_norm',how='left')
corrected['datetime_corrected_local']=corrected['raw_datetime_local']+pd.to_timedelta(corrected['timestamp_correction_min'],unit='m')
corrected['minutes_from_detected_ingestion_corrected']=(corrected['datetime_corrected_local']-corrected['corrected_ingestion_timestamp']).dt.total_seconds()/60
corrected['minutes_from_CBT_start_cal']=(corrected['datetime_corrected_local']-corrected['CBT_start_cal_dt_meta']).dt.total_seconds()/60
corrected['post_ingestion_by_flag']=corrected['ingested'].fillna(0).astype(float).ge(1)
corrected['cbt_physio_plausible_35_39']=corrected['cbt'].between(35,39,inclusive='both')
corrected=corrected.merge(meta_s.drop(columns=['CBT_start_cal_dt']),on='session_id_norm',how='left',suffixes=('','_meta'))

summary={
 'raw_rows':len(raw), 'sessions_in_raw':raw['session_id_norm'].nunique(), 'sessions_with_meta':int(check['CBT_start_cal_dt'].notna().sum()), 'sessions_with_ingestion_flag':int(check['flag_ingestion_raw'].notna().sum()), 'sessions_flagged_for_review':int(check['review_flag'].sum()), 'median_activation_to_ingestion_min_raw':float(check['first_to_ingestion_min_raw'].median()), 'median_correction_hours':float(check['timestamp_correction_hours'].dropna().median()), 'min_correction_hours':float(check['timestamp_correction_hours'].dropna().min()), 'max_correction_hours':float(check['timestamp_correction_hours'].dropna().max()), 'median_abs_alignment_residual_min_after_hour_shift':float(check['alignment_residual_min_after_hour_shift'].abs().median()), 'max_abs_alignment_residual_min_after_hour_shift':float(check['alignment_residual_min_after_hour_shift'].abs().max())
}
summary_df=pd.DataFrame([summary])

corrected.to_csv(OUTDIR/'01_AllCBT_cal_ingestion_hour_aligned.csv',index=False)
check.sort_values(['participant','session']).to_csv(OUTDIR/'cbt_ingestion_detection_and_hour_shift_by_session.csv',index=False)
check[check['review_flag']].sort_values(['participant','session']).to_csv(OUTDIR/'cbt_sessions_for_manual_review.csv',index=False)
summary_df.to_csv(OUTDIR/'cbt_hour_alignment_summary.csv',index=False)

# Hour shift summary
shift_counts=check.groupby('timestamp_correction_hours').size().reset_index(name='n_sessions').sort_values('timestamp_correction_hours')
shift_counts.to_csv(OUTDIR/'timestamp_correction_hour_counts.csv',index=False)

plt.figure(figsize=(8,5))
vals=check['timestamp_correction_hours'].dropna()
plt.hist(vals,bins=np.arange(vals.min()-0.5,vals.max()+1.5,1))
plt.xlabel('Applied timestamp correction (hours)'); plt.ylabel('Number of sessions')
plt.title('CBT timestamp corrections based on ingestion transition')
plt.tight_layout(); plt.savefig(OUTDIR/'timestamp_correction_hours_distribution.png',dpi=200); plt.close()

plt.figure(figsize=(9,5.5))
for sid,d in corrected.groupby('session_id_norm'):
    x=d['minutes_from_detected_ingestion_corrected']; mask=x.between(-90,180)
    if mask.any(): plt.plot(x[mask],d.loc[mask,'cbt'],alpha=.25,linewidth=.8)
plt.axvline(0,linestyle='--',linewidth=1); plt.axhline(35,linestyle=':',linewidth=1)
plt.xlabel('Minutes from detected ingestion after hour correction'); plt.ylabel('CBT / pill temperature (°C)')
plt.title('CBT traces around detected ingestion')
plt.tight_layout(); plt.savefig(OUTDIR/'all_sessions_temperature_around_detected_ingestion.png',dpi=200); plt.close()

plt.figure(figsize=(8,5))
plt.scatter(check['timestamp_correction_hours'],check['alignment_residual_min_after_hour_shift'],alpha=.8)
plt.axhline(0,linestyle='--',linewidth=1); plt.axhline(20,linestyle=':',linewidth=1); plt.axhline(-20,linestyle=':',linewidth=1)
plt.xlabel('Applied correction (hours)'); plt.ylabel('Corrected ingestion - CBT_start_cal (min)')
plt.title('Minute residual after hour-only correction')
plt.tight_layout(); plt.savefig(OUTDIR/'alignment_residual_after_hour_shift.png',dpi=200); plt.close()

# write method file
(Path(OUTDIR)/'fix_allcbt_timestamps_by_ingestion_hour.py').write_text(Path(__file__).read_text())
readme=f"""# AfterDark CBT timestamp correction — ingestion/hour-aligned version

This supersedes the earlier first-row alignment. CBT recordings can start before ingestion because the pills were activated before participants arrived. Therefore, the first raw CBT row should not be aligned to `CBT_start_cal`.

The correction here detects ingestion first, then applies an integer-hour shift so that the detected ingestion occurs in the manually corrected hour/date indicated by `CBT_start_cal`.

Detection:
- Primary: first row with `ingested == 1` in `01_AllCBT_cal.csv`.
- Validation: first transition to >=35 °C following room-temperature values.

Correction:
`datetime_corrected_local = raw_datetime_local + round((CBT_start_cal - detected_ingestion_raw) / 1 hour) * 1 hour`

This preserves the raw minute/second structure and only corrects the monitor clock hour/date offset.

Summary:
- Raw rows: {summary['raw_rows']}
- Sessions: {summary['sessions_in_raw']}
- Sessions with ingestion flag: {summary['sessions_with_ingestion_flag']}
- Median activation-to-ingestion interval: {summary['median_activation_to_ingestion_min_raw']:.1f} min
- Correction range: {summary['min_correction_hours']:.0f} to {summary['max_correction_hours']:.0f} hours
- Median absolute residual after hour correction: {summary['median_abs_alignment_residual_min_after_hour_shift']:.1f} min
- Sessions flagged for manual review: {summary['sessions_flagged_for_review']}

Main output:
- `01_AllCBT_cal_ingestion_hour_aligned.csv`
"""
(Path(OUTDIR)/'README.md').write_text(readme)

zip_path=BASE/'afterdark_allcbt_ingestion_hour_aligned.zip'
if zip_path.exists(): zip_path.unlink()
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
    for p in OUTDIR.iterdir():
        z.write(p,arcname=f'{OUTDIR.name}/{p.name}')

print(summary_df.to_string(index=False))
print('\nHour shift counts')
print(shift_counts.to_string(index=False))
print('\nReview sessions')
cols=['participant','session-id','scenario','CBT_start_cal','detected_ingestion_raw','temp_transition_raw','timestamp_correction_hours','alignment_residual_min_after_hour_shift','flag_vs_temp_transition_min']
print(check.loc[check['review_flag'],cols].to_string(index=False))
print('Wrote',zip_path)
