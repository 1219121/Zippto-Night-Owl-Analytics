"""Additional A/B AOV inference: user-clustered bootstrap, seed fixed. Run after core experiment."""
from pathlib import Path
import numpy as np
import pandas as pd
BASE=Path(__file__).resolve().parent
orders=pd.read_csv(BASE/'clean_orders.csv',low_memory=False)
a=pd.read_csv(BASE/'experiment_assignment.csv')
if a['customer_id'].duplicated().any():
    raise SystemExit('Duplicate customer IDs in experiment assignments')
if 'created_at_ist' not in orders:
    raise SystemExit('Need created_at_ist column in clean_orders.csv; rerun cleaning/timestamp verification first')
dt=pd.to_datetime(orders['created_at_ist'],errors='coerce')
if getattr(dt.dt,'tz',None) is not None:
    dt=dt.dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
orders['time_ist']=dt
if 'hour_band' in orders:
    night=orders['hour_band'].astype(str).str.lower().eq('night')
else:
    night=dt.dt.hour.between(0,3)
# assignment date-only is interpreted as launch midnight IST.
a['assigned_ist']=pd.to_datetime(a['assigned_at'],errors='raise')
o=orders.loc[night & dt.ge(pd.Timestamp('2026-09-28')) & dt.lt(pd.Timestamp('2026-11-23')),['customer_id','gmv','time_ist']].copy()
o=o.merge(a[['customer_id','experiment_group','assigned_ist']],how='inner',on='customer_id',validate='many_to_one')
o=o.loc[o['time_ist'].ge(o['assigned_ist'])]
o['gmv']=pd.to_numeric(o['gmv'],errors='coerce')
o=o.dropna(subset=['gmv'])
user=o.groupby(['experiment_group','customer_id']).agg(gmv=('gmv','sum'),orders=('gmv','size')).reset_index()
all_user=a[['experiment_group','customer_id']].merge(user,on=['experiment_group','customer_id'],how='left',validate='one_to_one').fillna({'gmv':0,'orders':0})
rng=np.random.default_rng(2026)
groups={g:all_user.loc[all_user.experiment_group.eq(g),['gmv','orders']].to_numpy(dtype=float) for g in ['control','free_delivery']}
def aov(arr):
    total=arr[:,1].sum()
    return arr[:,0].sum()/total if total else float('nan')
point=aov(groups['free_delivery'])-aov(groups['control'])
B=1000
boot=np.empty(B)
for b in range(B):
    sample={g:arr[rng.integers(len(arr),size=len(arr))] for g,arr in groups.items()}
    boot[b]=aov(sample['free_delivery'])-aov(sample['control'])
lo,hi=np.nanpercentile(boot,[2.5,97.5])
print('========== USER-CLUSTERED AOV BOOTSTRAP ==========')
print('Control AOV:',round(aov(groups['control']),2))
print('Free Delivery AOV:',round(aov(groups['free_delivery']),2))
print('AOV difference:',round(point,2),'INR/order')
print('Bootstrap percentile 95% CI:',round(lo,2),'to',round(hi,2),'INR/order')
print('Significant at 5% by this CI:',bool(lo>0 or hi<0))
print('Bootstrap is exploratory. Review distribution, sample independence and design before final interpretation.')
