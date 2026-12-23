"""Run: python final_validation.py
Checks proven counts, expected source files and summary statistics.
Does not change your data. Review FAIL/WARNING before submission.
"""
from pathlib import Path
import json
import pandas as pd

BASE=Path(__file__).resolve().parent
p=BASE/'clean_orders.csv'
if not p.exists():
    raise SystemExit('FAIL: clean_orders.csv must be in project folder')
df=pd.read_csv(p,low_memory=False)
print('========== FINAL DATA AUDIT ==========')
checks=[]
def check(label,actual,expected):
    ok=actual==expected
    print(('PASS' if ok else 'CHECK'),label,':',actual,'(reference:',expected,')')
    checks.append((label,ok))
check('Clean delivered order count',len(df),316981)
check('Unique order_id',int(df['order_id'].nunique()),316981)
check('21-column cleaned schema',len(df.columns),21)
print('Missing-value counts (top 10):')
print(df.isna().sum().sort_values(ascending=False).head(10))
if 'city' in df:
    print('Cities:',sorted(df['city'].dropna().unique().tolist()))
for fname in ['experiment_assignment.csv','cost_rider_by_hour.csv','cost_sheet.json','clean_refunds.csv','dashboard.py','experiment_analysis.py']:
    print(('PASS' if (BASE/fname).exists() else 'MISSING'),fname)
a_path=BASE/'experiment_assignment.csv'
if a_path.exists():
    a=pd.read_csv(a_path)
    check('Assigned user count',len(a),42000)
    if 'customer_id' in a:
        check('Unique assigned users',a['customer_id'].nunique(),42000)
    print('Assignment group sizes:',a['experiment_group'].value_counts().to_dict())
    print('Raw assignment dates:',a['assigned_at'].value_counts().to_dict())
if 'created_at_ist' in df:
    dates=pd.to_datetime(df['created_at_ist'],errors='coerce')
    if getattr(dates.dt,'tz',None) is not None:
        dates=dates.dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
    launch=df[(dates>=pd.Timestamp('2026-09-28')) & (dates<pd.Timestamp('2026-11-23'))]
    print('Launch window rows (all hour bands):',len(launch))
    check('Launch window orders',len(launch),173726)
    if 'hour_band' in launch:
        check('Night launch orders',int(launch['hour_band'].astype(str).str.lower().eq('night').sum()),29343)
else:
    print('CHECK: created_at_ist not present. Verify source-specific timezone conversion in cleaning script.')
print('Audit reference outcomes are based on earlier runs, not replacements for actual file checks.')
print('Overall:', 'CHECK ISSUES' if not all(ok for _,ok in checks) else 'REFERENCE CHECKS PASS')
