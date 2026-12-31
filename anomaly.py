"""Conservative, explainable anomaly triage; not a fraud classifier."""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

def numeric(s):
    return pd.to_numeric(s, errors='coerce').replace([np.inf,-np.inf],np.nan)

def candidates(df, key=None, date=None, conservative=True):
    """Return row labels and evidence. Baseline replicates the V1.0 model."""
    features=pd.DataFrame({c:numeric(df[c]) for c in df.columns if c not in {key,date}}, index=df.index)
    features=features.loc[:,features.notna().mean()>=.8]
    features=features.loc[:,features.nunique()>1]
    if conservative:
        # Avoid obvious ID-like names, even when not selected as the key.
        features=features.loc[:,[not (str(c).lower().endswith('_id') or str(c).lower()=='id') for c in features]]
    sample=features.dropna()
    if len(sample)<20 or sample.shape[1]==0:
        return {}
    # Identical model and random state across baseline and conservative mode.
    model=IsolationForest(n_estimators=100,contamination=.02,random_state=42,n_jobs=1)
    pred=model.fit_predict(sample)
    if not conservative:
        return {i:[] for i in sample.index[pred==-1]}
    robust=pd.DataFrame(index=sample.index)
    for c in sample:
        x=sample[c].astype(float)
        q10,q50,q90=x.quantile([.1,.5,.9])
        # Compress clearly right-skewed nonnegative features.
        transformed=np.log1p(x) if x.min()>=0 and q90-q50>2.5*max(q50-q10,1e-12) else x
        med=transformed.median()
        mad=(transformed-med).abs().median()
        scale=1.4826*mad
        if scale<=0:
            scale=(transformed.quantile(.75)-transformed.quantile(.25))/1.349
        if scale>0 and np.isfinite(scale):
            robust[c]=(transformed-med).abs()/scale
    evidence={}
    for i in sample.index[pred==-1]:
        reasons=[str(c) for c in robust if robust.loc[i,c]>=6]
        if reasons: evidence[i]=reasons
    return evidence
