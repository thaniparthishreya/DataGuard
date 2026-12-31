import pandas as pd
import pytest
from engine import *

def test_demo():
    d=demo(); f=audit(d,'revenue','transaction_id','date'); selected=[k for k,v in f.items() if v['action']!='review']; out=simulate(d,'revenue',f,selected)
    assert len(d)==1002 and len(out)==999
    assert total(d,'revenue')==239553 and total(out,'revenue')==215001
    assert breakdown(d,'revenue',f,selected).change.sum()==-24552
    assert not out.transaction_id.duplicated().any()
    assert out.unit_price.isna().sum()==1

def test_overlap():
    d=pd.DataFrame({'id':[1,1,2],'date':['2027-01-01','2027-01-01','2026-01-01'],'quantity':[1,1,2],'unit_price':[2,2,3],'revenue':[100,100,8]}); f=audit(d,'revenue','id','date',ml=False); s=list(f); out=simulate(d,'revenue',f,s)
    assert len(out)==1 and total(out,'revenue')==6
    assert breakdown(d,'revenue',f,s).change.sum()==-202
    assert total(d,'revenue')==208

def test_conflicts():
    d=pd.DataFrame({'id':[1,1,1],'x':[2,2,3]}); f=audit(d,'x','id',ml=False); assert f['Conflicting record keys']['rows']==[0,1,2]; assert f['Conflicting record keys']['action']=='review'

def test_invalid():
    d=pd.DataFrame({'x':['bad',float('inf'),2,None]}); f=audit(d,'x',ml=False); assert total(d,'x')==2; assert f['Invalid metric']['rows']==[0,1]

def test_ml():
    d=demo(); f=audit(d,'revenue','transaction_id','date'); assert f['ML anomalies']['action']=='review'; assert f==audit(d,'revenue','transaction_id','date')

def test_html():
    d=pd.DataFrame({'<script>':[1]}); assert '<script>' not in html_report(d,'<script>',{},[])

def test_no_selection():
    d=demo(); pd.testing.assert_frame_equal(d,simulate(d,'revenue',{},[]))

from datasets import dataset,SPECS
from benchmark import scores
@pytest.mark.parametrize('name',list(SPECS))
def test_domains(name):
    d,truth=dataset(name,71); metric,key,date=SPECS[name]; f=audit(d,metric,key,date,ml=False)
    assert f['Duplicate records']['rows']==[1000,1001]
    assert f['Invalid or out-of-period dates']['rows']==[10]
    assert 30 in f['Missing values']['rows']
    assert 20 in f['Statistical outliers']['rows']
    selected=[k for k,v in f.items() if v['action']!='review']; out=simulate(d,metric,f,selected)
    assert len(out)==999 and abs(breakdown(d,metric,f,selected).change.sum()-(total(out,metric)-total(d,metric)))<.01

def test_small_constant():
    d=pd.DataFrame({'x':[0,0,0]}); f=audit(d,'x'); assert 'ML anomalies' not in f; assert total(d,'x')==0

def test_all_invalid():
    d=pd.DataFrame({'x':['bad',None,'inf']}); f=audit(d,'x'); assert total(d,'x')==0 and len(f['Invalid metric']['rows'])==2

def test_unfamiliar_columns():
    d=pd.DataFrame({'value':[1,2,3],'label':['a','b','c']}); assert audit(d,'value')=={}

def test_scores():
    assert scores({1,2},{2,3})['f1']==.5

def test_review_not_applied():
    d=pd.DataFrame({'x':[1,None,100]}); f=audit(d,'x'); pd.testing.assert_frame_equal(d,simulate(d,'x',f,list(f)))

def test_large_retail_dates():
    d,_=dataset('Retail transactions',211,10000); assert audit(d,'revenue','transaction_id','date',ml=False)['Invalid or out-of-period dates']['rows']==[10]

from anomaly import candidates
from datasets import benchmark_dataset

def test_conservative_review_is_subset_of_baseline_for_demo():
    d=demo()
    assert set(candidates(d,'transaction_id','date',True)) <= set(candidates(d,'transaction_id','date',False))

def test_clean_constant_and_missing_features():
    d=pd.DataFrame({'x':[2]*30,'y':[None]*30,'id':range(30)})
    assert candidates(d,'id')=={}

def test_injection_reproducibility_and_disjoint_labels():
    a,r,s=benchmark_dataset('Financial transactions',307,1000)
    b,r2,s2=benchmark_dataset('Financial transactions',307,1000)
    pd.testing.assert_frame_equal(a,b)
    assert r==r2 and s==s2 and not(r&s)
    assert len(r)==6 and len(s)==3 and len(a)==1002

def test_mixed_date_formats():
    d=pd.DataFrame({'date':['2026-01-01','01/02/2026','bad'],'x':[1,2,3]})
    f=audit(d,'x',date='date',ml=False)
    assert f['Invalid or out-of-period dates']['rows']==[2]

def test_report_contains_impact_and_escaped_reason():
    d=demo(); f=audit(d,'revenue','transaction_id','date')
    f['Missing values']['reason']='<script>alert(1)</script>'
    report=html_report(d,'revenue',f,[k for k,v in f.items() if v['action']!='review'])
    assert '215,001.00' in report and '-24,552.00' in report
    assert '<script>' not in report and '&lt;script&gt;' in report

def test_benchmark_artifact_uses_common_labels():
    import json
    from pathlib import Path
    result=json.loads(Path('benchmark_results.json').read_text())
    assert len(result['results'])==9 and len(result['clean'])==3
    for r in result['results']:
        for method in result['micro']:
            assert r[method]['tp']+r[method]['fn']==r['label_count']
        assert r['reconciles']
