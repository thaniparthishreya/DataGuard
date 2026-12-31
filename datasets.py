import numpy as np
import pandas as pd
from engine import demo

SPECS={'Retail transactions':('revenue','transaction_id','date'),'Financial transactions':('amount','transaction_id','date'),'Public statistics':('population','region_id','date')}

def dataset(name,seed=42,n=1000):
    if n<100: raise ValueError('At least 100 rows required')
    if name=='Retail transactions':
        # Preserve original demo, including its date range for 1,000 rows.
        d=demo(seed,n); truth={10,20,30,n,n+1}
        return d,truth
    rng=np.random.default_rng(seed)
    dates=pd.Timestamp('2026-01-01')+pd.to_timedelta(np.arange(n)%365,unit='D')
    if name=='Financial transactions':
        d=pd.DataFrame({'transaction_id':range(1,n+1),'date':dates.strftime('%Y-%m-%d'),'amount':rng.lognormal(4.5,.6,n).round(2),'account_type':rng.choice(['personal','business'],n),'risk_score':rng.uniform(0,1,n).round(3)})
        d.loc[20,'amount']=100000; d.loc[30,'account_type']=None
    elif name=='Public statistics':
        d=pd.DataFrame({'region_id':range(1,n+1),'date':dates.strftime('%Y-%m-%d'),'population':rng.integers(1000,50000,n),'households':rng.integers(200,900,n),'region':rng.choice(['North','South','East','West'],n)})
        d.loc[20,'population']=5000000; d.loc[30,'region']=None
    else: raise ValueError('Unknown dataset')
    d.loc[10,'date']='2027-01-01'
    return pd.concat([d,d.iloc[[40,50]]],ignore_index=True),{10,20,30,n,n+1}

def benchmark_dataset(name,seed,n,dirty=True):
    """Randomized, disjoint injections with labels separate from data.
    Spikes are simulated unusual values, not necessarily invalid business records.
    """
    rng=np.random.default_rng(seed)
    metric,key,date=SPECS[name]
    dates=pd.Timestamp('2026-01-01')+pd.to_timedelta(np.arange(n)%365,unit='D')
    d=pd.DataFrame({key:np.arange(1,n+1),date:dates.strftime('%Y-%m-%d')})
    if name=='Retail transactions':
        d['quantity']=rng.integers(1,8,n); d['unit_price']=rng.integers(10,100,n).astype(float)
        d[metric]=d.quantity*d.unit_price
        missing_col='unit_price'
    elif name=='Financial transactions':
        d[metric]=rng.lognormal(4.5,.6,n).round(2); d['account_type']=rng.choice(['personal','business'],n); d['risk_score']=rng.uniform(0,1,n)
        missing_col='account_type'
    else:
        d[metric]=rng.integers(1000,50000,n); d['households']=rng.integers(200,900,n); d['region']=rng.choice(['North','South','East','West'],n)
        missing_col='region'
    d[metric]=d[metric].astype(float)
    if not dirty: return d, set(),set()
    # Variable spike severity: hard and easy cases, distinct from deterministic violations.
    count=max(3,round(n*.003))
    ids=rng.choice(n,size=count+6,replace=False)
    spikes=ids[:count]
    for j,i in enumerate(spikes):
        factor=[4,12,50][j%3]
        if name=='Retail transactions':
            d.loc[i,'quantity']*=factor
            d.loc[i,metric]=d.loc[i,'quantity']*d.loc[i,'unit_price']
        else: d.loc[i,metric]*=factor
    d.loc[ids[count:count+2],date]='2027-01-01'
    d.loc[ids[count+2:count+4],missing_col]=None
    d=pd.concat([d,d.iloc[ids[count+4:count+6]]],ignore_index=True)
    return d,set(map(int,ids[count:count+4]))|{n,n+1},set(map(int,spikes))
