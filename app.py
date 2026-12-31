import json,urllib.request
from pathlib import Path
from datasets import dataset,SPECS
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from engine import demo,audit,simulate,total,breakdown,report_table,summary,html_report,numeric
st.set_page_config(page_title='DataGuard',page_icon='🛡️',layout='wide')
st.markdown('''<style>.block-container{padding-top:2rem;max-width:1250px} [data-testid="stMetric"]{background:#172b40;border:1px solid #29465a;border-radius:12px;padding:16px} h1,h2,h3{letter-spacing:-.025em}</style>''',unsafe_allow_html=True)
st.title('DataGuard'); st.caption('Data integrity & decision impact  ·  v1.1')
st.sidebar.header('Data source')
source=st.sidebar.selectbox('Choose a demonstration',list(SPECS))
st.sidebar.caption('Or upload your own data below.')
f=st.sidebar.file_uploader('Upload CSV or Excel',type=['csv','xlsx'])
try: df=(pd.read_csv(f) if f.name.lower().endswith('.csv') else pd.read_excel(f)) if f else dataset(source)[0]
except Exception as e: st.error(f'Unable to read file: {e}'); st.stop()
if df.empty: st.warning('Upload a nonempty dataset.'); st.stop()
df=df.reset_index(drop=True); cols=list(df.columns)
if len(df)>100000: st.error('Please use at most 100,000 rows.'); st.stop()
if not df.columns.is_unique: st.error('Column names must be unique.'); st.stop()
metric_default,key_default,date_default=SPECS[source] if not f else ('revenue','transaction_id','date')
import hashlib
source_id=hashlib.sha256(f.getvalue()).hexdigest() if f else source
st.sidebar.header('Audit settings')
metric=st.sidebar.selectbox('Metric to sum',cols,index=cols.index(metric_default) if metric_default in cols else 0,key='metric_'+source_id)
key=st.sidebar.selectbox('Unique record key (optional)',[None]+cols,index=cols.index(key_default)+1 if key_default in cols else 0,key='key_'+source_id)
date=st.sidebar.selectbox('Reporting date (optional)',[None]+cols,index=cols.index(date_default)+1 if date_default in cols else 0,key='date_'+source_id)
year=st.sidebar.number_input('Reporting year',1900,2100,2026); ml=st.sidebar.checkbox('Enable conservative ML alerts',True,help='Isolation Forest candidates require robust feature evidence; may miss subtle anomalies.')
st.sidebar.caption('Demo data is synthetic. Uploaded data is processed by the app server. External AI is opt-in.')
def run_audit(df,metric,key,date,year,ml): return audit(df,metric,key,date,year,ml)
findings=run_audit(df,metric,key,date,year,ml); flagged=set(i for v in findings.values() for i in v['rows'])
st.caption(f'{f.name if f else source+" · synthetic demo"} · {len(cols)} columns')
if f: st.caption('For private data, run locally rather than uploading to a public deployment.')
a,b,c,d=st.columns(4); a.metric('Records',f'{len(df):,}'); b.metric('Flagged records',len(flagged)); c.metric('Finding categories',len(findings)); d.metric('Flagged share',f'{len(flagged)/len(df):.1%}')
if numeric(df[metric]).isna().any(): st.warning('Some metric values are missing or invalid and are omitted from totals.')
st.caption('Inspect evidence, simulate proposed corrections, then export. Statistical and ML alerts require human review.')
overview,investigation,impact,export,evaluation=st.tabs(['Overview','Investigation','Decision impact','Export','Evaluation'])
with overview:
    st.subheader('Dataset health')
    core=set(i for k,v in findings.items() if k!='Statistical outliers' for i in v['rows'])
    st.write(f'**{len(core):,} priority review rows** · rule findings and corroborated ML alerts. Broader IQR alerts remain visible as exploratory evidence.')
    counts=pd.DataFrame([{'Finding':k,'Rows':len(v['rows']),'Type':'Exploratory IQR' if k=='Statistical outliers' else 'Corroborated ML' if k=='ML anomalies' else 'Rule finding'} for k,v in findings.items()])
    if not counts.empty:
        chart=px.bar(counts.sort_values('Rows'),x='Rows',y='Finding',orientation='h',color='Type',color_discrete_map={'Rule finding':'#2dd4bf','Corroborated ML':'#60a5fa','Exploratory IQR':'#f5b971'})
        chart.update_layout(yaxis_title=None,xaxis_title='Flagged rows',legend_title_text='',margin=dict(l=20,r=20,t=24,b=20),legend=dict(orientation='h',y=-.25))
        st.plotly_chart(chart,use_container_width=True)
    else:
        st.success('No findings under the selected checks. This is not a guarantee of data quality.')
    st.dataframe(df.head(100),use_container_width=True,hide_index=True); st.caption('Preview: first 100 rows. Findings can overlap.')
with investigation:
    st.subheader('Evidence and recommended actions')
    ranked=[]
    for k,v in findings.items():
        if v['action']!='review': ranked.append({'Finding':k,'Standalone change':total(simulate(df,metric,findings,[k]),metric)-total(df,metric)})
    if ranked:
        ranking=pd.DataFrame(ranked); ranking=ranking.loc[ranking['Standalone change'].abs().sort_values(ascending=False).index]
        st.caption('Prioritize by absolute standalone metric impact. Contributions may overlap; do not sum these estimates.')
        st.dataframe(ranking,use_container_width=True,hide_index=True)
    for name,v in findings.items():
        with st.expander(f'{v["severity"]} · {name} · {len(v["rows"])} rows'):
            st.write(v['reason']); st.write('Proposed action:',v['action']); st.dataframe(df.loc[v['rows']],use_container_width=True)
            if v.get('evidence'):
                st.dataframe(pd.DataFrame([{'Row position':i,'Corroborating features':', '.join(c)} for i,c in v['evidence'].items()]),hide_index=True,use_container_width=True)
    st.info('Missing values, conflicting keys and anomalies require human review. They are not automatically removed.')
with impact:
    st.subheader('Decision impact simulator')
    options=[k for k,v in findings.items() if v['action']!='review']
    selected=st.multiselect('Choose proposed corrections to simulate',options,key='corrections_'+str(source)+str(metric)+str(key)+str(date)+str(year)+source_id)
    adjusted=simulate(df,metric,findings,selected); before=total(df,metric); after=total(adjusted,metric); delta=after-before
    a,b,c,d=st.columns(4); a.metric('Original total',f'{before:,.2f}'); b.metric('Scenario total',f'{after:,.2f}'); c.metric('Change',f'{delta:,.2f}'); d.metric('Relative change',f'{delta/before:.2%}' if before else 'N/A')
    steps=breakdown(df,metric,findings,selected)
    fig=go.Figure(go.Waterfall(x=['Original']+steps.finding.tolist()+['Scenario'],measure=['absolute']+['relative']*len(steps)+['total'],y=[before]+steps.change.tolist()+[0],increasing={'marker':{'color':'#2dd4bf'}},decreasing={'marker':{'color':'#fb7185'}},totals={'marker':{'color':'#60a5fa'}})); fig.update_layout(height=420,showlegend=False)
    fig.update_layout(margin=dict(l=20,r=20,t=24,b=50),yaxis_title=metric,separators='.,')
    st.plotly_chart(fig,use_container_width=True); st.dataframe(steps,use_container_width=True,hide_index=True); st.caption('Incremental contributions use exclusion-first order to avoid double counting. Scenario is not a confirmed correction.')
    st.subheader('Investigator brief'); st.write(summary(df,metric,findings,selected))
    for k,v in findings.items():
        if v['action']=='review': st.write(f'• {k}: {v["reason"]}')
    with st.expander('Optional Gemini explanation'):
        st.caption('Sends only aggregate counts, actions and scenario totals to Google; no raw rows. External output may be inaccurate. Bring your own key with available free quota; no API call is needed for local features. Do not enable paid billing for this demo.')
        api=st.text_input('Gemini API key',type='password',value=''); model=st.text_input('Model ID','gemini-2.5-flash'); consent=st.checkbox('I confirm my key has available free quota and consent to sharing aggregate audit information with Google')
        if st.button('Generate AI explanation',disabled=not(api and consent)):
            try:
                import re
                if not re.fullmatch(r'[A-Za-z0-9._-]+',model): raise ValueError('Invalid model ID')
                evidence={'before':before,'after':after,'excluded':len(df)-len(adjusted),'findings':[{'category':k,'count':len(v['rows']),'action':v['action'],'selected':k in selected} for k,v in findings.items()]}
                prompt='Explain these audit aggregates in plain English. Do not invent numbers, treat anomalies as suspected, and distinguish scenarios from confirmed corrections. '+json.dumps(evidence)
                req=urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',data=json.dumps({'contents':[{'parts':[{'text':prompt}]}]}).encode(),headers={'Content-Type':'application/json','x-goog-api-key':api})
                with urllib.request.urlopen(req,timeout=30) as response: result=json.load(response)
                st.text(' '.join(p.get('text','') for p in result['candidates'][0]['content']['parts']))
            except Exception: st.warning('Gemini request failed. Check key, model availability and quota. Local investigator remains available.')
with export:
    st.subheader('Export reviewed scenario'); st.write(summary(df,metric,findings,selected))
    st.caption('CSV files preserve your input values; inspect untrusted text before opening in spreadsheet software.')
    st.download_button('Download scenario CSV',adjusted.to_csv(index=False),'scenario.csv','text/csv'); st.download_button('Download audit CSV',report_table(findings,selected).to_csv(index=False),'audit.csv','text/csv'); st.download_button('Download HTML audit report',html_report(df,metric,findings,selected),'audit.html','text/html')

with evaluation:
    st.subheader('Reproducible evaluation')
    result=json.loads(Path(__file__).with_name('benchmark_results.json').read_text())
    st.write('Paired comparison of the original fixed-contamination model and V1.1 conservative alerts on identical synthetic rows and labels.')
    a,b,c=st.columns(3)
    a.metric('Corrupted benchmark rows',f"{sum(r['rows'] for r in result['results']):,}")
    b.metric('Paired runs',len(result['results']))
    c.metric('Clean control rows',f"{sum(r['rows'] for r in result['clean']):,}")
    labels={'rules':'Rules','iqr':'IQR','legacy_ml':'V1.0 ML','gated_ml':'V1.1 ML','legacy_combined':'V1.0 union','gated_combined':'V1.1 union','priority':'Rules + V1.1 ML'}
    target=st.radio('Evaluation target',['All injected rows','Spike-only ML comparison'],horizontal=True)
    metrics=result['micro'] if target=='All injected rows' else result['spike_micro']
    means=pd.DataFrame([{'Method':labels[k],**v} for k,v in metrics.items()])
    chart=px.bar(means,x='Method',y=['precision','recall','f1'],barmode='group',range_y=[0,1],color_discrete_sequence=['#2dd4bf','#60a5fa','#f5b971'])
    chart.update_layout(yaxis_tickformat='.0%',yaxis_title='Micro-averaged score',legend_title_text='',margin=dict(l=20,r=20,t=20,b=60))
    st.plotly_chart(chart,use_container_width=True)
    st.dataframe(means,hide_index=True,use_container_width=True)
    st.caption('Spike-only excludes known rule-injection rows from both models. All-injection scores share a single ground truth. Predicted-but-uninjected rows count as unmatched alerts, not proven false alarms. Micro-average pools row counts.')
    st.subheader('Clean controls')
    st.dataframe(pd.DataFrame(result['clean']),hide_index=True,use_container_width=True)
    st.caption('No injected errors in these runs; alert counts are shown instead of precision or recall.')
    with st.expander('Per-run metrics and reproducibility'):
        rows=[]
        for r in result['results']:
            for method in metrics:
                v=r[method] if target=='All injected rows' else r['spike_only'][method]
                rows.append({'Dataset':r['dataset'],'Seed':r['seed'],'Rows':r['rows'],'Method':labels[method],**v})
        st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
        st.dataframe(pd.DataFrame([{k:r[k] for k in ['dataset','seed','rows','seconds','reconciles']} for r in result['results']]),hide_index=True,use_container_width=True)
        st.json(result['environment'])
    st.warning('Synthetic evaluation only. Conservative gating trades recall for fewer alerts. The model fits each input batch; no proof of real-world detection or fraud classification. Timing is machine-specific.')
    st.download_button('Download benchmark results',json.dumps(result,indent=2),'benchmark_results.json','application/json')
