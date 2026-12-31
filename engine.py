import pandas as pd
import numpy as np
from anomaly import candidates
import html


def demo(seed=42,n=1000):
    rng=np.random.default_rng(seed)
    d=pd.DataFrame({'transaction_id':range(1,n+1),'date':(pd.Timestamp('2026-01-01')+pd.to_timedelta((np.arange(n)/3).astype(int)%365,unit='D')).strftime('%Y-%m-%d'),'quantity':rng.integers(1,8,n),'unit_price':rng.integers(10,100,n)})
    d['revenue']=d.quantity*d.unit_price
    d.loc[10,'date']='2027-01-01'; d.loc[20,'revenue']=24000; d.loc[30,'unit_price']=np.nan
    return pd.concat([d,d.iloc[[40,50]]],ignore_index=True)

def numeric(s):
    return pd.to_numeric(s,errors='coerce').replace([np.inf,-np.inf],np.nan)

def audit(df,metric,key=None,date=None,year=2026,ml=True,conservative=True):
    findings={}
    def add(name,mask,action,reason,severity):
        ids=df.index[mask.fillna(False)].tolist()
        if ids: findings[name]={'rows':ids,'action':action,'reason':reason,'severity':severity}
    missing=df.isna() | df.astype(str).apply(lambda s:s.str.strip().eq(''))
    add('Missing values',missing.any(axis=1),'review','Required context may be incomplete; verify missing cells.','Review')
    exact=df.duplicated(keep='first')
    add('Duplicate records',exact,'exclude','Identical rows after the first occurrence; confirm repeated events are not legitimate.','High')
    if key:
        # Detect distinct records sharing a key, including groups containing exact duplicates.
        distinct=df.drop_duplicates(); keys=distinct.loc[distinct[key].notna() & distinct[key].duplicated(keep=False),key]
        add('Conflicting record keys',df[key].isin(keys),'review','Same key has differing values; resolve manually.','High')
    x=numeric(df[metric]); add('Invalid metric',x.isna() & ~missing[metric],'review','Non-numeric or infinite metric values are omitted from sums.','High')
    if date:
        dates=pd.to_datetime(df[date].astype(str),errors='coerce',utc=True,format='mixed')
        add('Invalid or out-of-period dates',dates.isna() | dates.dt.year.ne(year),'exclude','Date cannot be parsed or falls outside the selected UTC reporting year.','High')
    q1,q3=x.quantile([.25,.75]); spread=q3-q1
    if spread>0: add('Statistical outliers',(x<q1-1.5*spread)|(x>q3+1.5*spread),'review','Outside 1.5 × IQR fences; unusual does not mean incorrect.','Review')
    if metric=='revenue' and {'quantity','unit_price'}.issubset(df.columns):
        expected=(numeric(df.quantity)*numeric(df.unit_price)).replace([np.inf,-np.inf],np.nan)
        add('Revenue arithmetic mismatch',expected.notna() & x.notna() & ((expected-x).abs()>.01),'recalculate','Assumes revenue equals quantity × unit price, without discounts or taxes.','High')
    if ml:
        evidence=candidates(df,key,date,conservative)
        if evidence:
            reason=('Isolation Forest candidate corroborated by a robust feature deviation (≥6 scaled MAD/IQR units); review only.' if conservative else 'Isolation Forest flags unusual combinations; fixed 2% contamination; review only.')
            add('ML anomalies',pd.Series(df.index.isin(evidence),index=df.index),'review',reason,'Review')
            findings['ML anomalies']['evidence']=evidence
    return findings

def simulate(df,metric,findings,selected):
    out=df.copy(); excluded=set()
    for name in selected:
        f=findings[name]
        if f['action']=='exclude': excluded.update(f['rows'])
    out=out.drop(index=list(excluded))
    for name in selected:
        f=findings[name]
        if f['action']=='recalculate':
            ids=out.index.intersection(f['rows']); out[metric]=out[metric].astype(object); out.loc[ids,metric]=numeric(out.loc[ids,'quantity'])*numeric(out.loc[ids,'unit_price'])
    return out

def total(df,metric): return float(numeric(df[metric]).sum())

def breakdown(df,metric,findings,selected):
    # Fixed exclusion-first order, incremental effects reconcile exactly.
    order=[k for k in findings if k in selected and findings[k]['action']=='exclude']+[k for k in findings if k in selected and findings[k]['action']=='recalculate']
    previous=total(df,metric); rows=[]; active=[]
    for k in order:
        active.append(k); out=simulate(df,metric,findings,active); now=total(out,metric)
        rows.append({'finding':k,'change':now-previous,'scenario_total':now}); previous=now
    return pd.DataFrame(rows,columns=['finding','change','scenario_total'])

def report_table(findings,selected):
    return pd.DataFrame([{'finding':k,'count':len(v['rows']),'action':v['action'],'severity':v['severity'],'selected':k in selected,'reason':v['reason'],'row_positions':','.join(map(str,v['rows']))} for k,v in findings.items()],columns=['finding','count','action','severity','selected','reason','row_positions'])

def summary(df,metric,findings,selected):
    out=simulate(df,metric,findings,selected); before=total(df,metric); after=total(out,metric)
    return f'Selected scenario changes {metric} by {after-before:,.2f} ({before:,.2f} → {after:,.2f}); {len(df)-len(out)} rows excluded. Review assumptions and unresolved findings before relying on the result.'

def html_report(df,metric,findings,selected):
    from report import render_report
    return render_report(df,metric,findings,selected)
