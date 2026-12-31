"""Fixed protocol: paired comparison, same rows and ground truth for every method."""
import json,time,platform
from pathlib import Path
import numpy as np
import pandas as pd
import sklearn
from datasets import benchmark_dataset,SPECS
from engine import audit,simulate,total,breakdown
from anomaly import candidates

def scores(truth,pred):
    tp=len(truth&pred); p=tp/len(pred) if pred else 0; r=tp/len(truth) if truth else 0
    return {'precision':p,'recall':r,'f1':2*p*r/(p+r) if p+r else 0,'tp':tp,'fp':len(pred-truth),'fn':len(truth-pred)}

def aggregate(rows,methods):
    output={}
    for method in methods:
        tp,fp,fn=[sum(r[method][k] for r in rows) for k in ('tp','fp','fn')]
        p=tp/(tp+fp) if tp+fp else 0; r=tp/(tp+fn) if tp+fn else 0
        output[method]={'precision':p,'recall':r,'f1':2*p*r/(p+r) if p+r else 0,'tp':tp,'fp':fp,'fn':fn}
    return output

def run():
    results=[]; clean=[]
    methods=['rules','iqr','legacy_ml','gated_ml','legacy_combined','gated_combined','priority']
    for name,(metric,key,date) in SPECS.items():
        for seed,n in [(307,1000),(419,1000),(523,10000)]:
            d,rule_truth,spikes=benchmark_dataset(name,seed,n)
            truth=rule_truth|spikes
            start=time.perf_counter(); f=audit(d,metric,key,date,ml=True); elapsed=time.perf_counter()-start
            rules={i for k,v in f.items() if k not in ['Statistical outliers','ML anomalies'] for i in v['rows']}
            iqr=set(f.get('Statistical outliers',{}).get('rows',[]))
            new=set(f.get('ML anomalies',{}).get('rows',[]))
            old=set(candidates(d,key,date,False))
            predictions=[rules,iqr,old,new,rules|iqr|old,rules|iqr|new,rules|new]
            selected=[k for k,v in f.items() if v['action']!='review']; out=simulate(d,metric,f,selected)
            results.append({'dataset':name,'seed':seed,'rows':len(d),'label_count':len(truth),'spike_count':len(spikes),'seconds':round(elapsed,4),'reconciles':bool(abs(breakdown(d,metric,f,selected).change.sum()-(total(out,metric)-total(d,metric)))<.01),**{m:scores(truth,p) for m,p in zip(methods,predictions)},'spike_only':{m:scores(spikes,p-rule_truth) for m,p in [('legacy_ml',old),('gated_ml',new)]}})
        d,_,_=benchmark_dataset(name,607,1000,dirty=False)
        old=set(candidates(d,key,date,False)); new=set(candidates(d,key,date,True))
        clean.append({'dataset':name,'rows':len(d),'legacy_ml_alerts':len(old),'gated_ml_alerts':len(new)})
    return {'protocol':'Paired synthetic comparison; common all-injection labels, separately spike-only after excluding rule-injection rows. No labels used during fitting. Heuristic fixed before running new seeds. Clean runs report alerts, not precision.','environment':{'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,'sklearn':sklearn.__version__},'results':results,'micro':aggregate(results,methods),'spike_micro':aggregate([r['spike_only'] for r in results],['legacy_ml','gated_ml']),'clean':clean}
if __name__=='__main__':
    result=run(); Path(__file__).with_name('benchmark_results.json').write_text(json.dumps(result,indent=2)); print(json.dumps({k:result[k] for k in ['micro','spike_micro','clean']},indent=2))
