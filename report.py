"""Self-contained, escaped, responsive audit report."""
from html import escape
from engine import simulate,total,breakdown,report_table

def render_report(df,metric,findings,selected):
    out=simulate(df,metric,findings,selected)
    before,after=total(df,metric),total(out,metric)
    cards=[('Original total',f'{before:,.2f}'),('Scenario total',f'{after:,.2f}'),('Change',f'{after-before:+,.2f}'),('Rows excluded',str(len(df)-len(out)))]
    tiles=''.join(f'<div class="tile"><small>{escape(k)}</small><strong>{escape(v)}</strong></div>' for k,v in cards)
    sections=[]
    for name,v in findings.items():
        positions=', '.join(map(str,v['rows']))
        evidence='; '.join(f'{i}: {", ".join(cols)}' for i,cols in v.get('evidence',{}).items())
        detail=f'<p><b>Corroborating features (row: columns):</b> {escape(evidence)}</p>' if evidence else ''
        status='Selected for simulation' if name in selected and v['action']!='review' else 'Review only' if v['action']=='review' else 'Not selected'
        sections.append(f'<article><div class="heading"><h3>{escape(name)}</h3><span>{escape(v["severity"])} · {len(v["rows"])} rows</span></div><p>{escape(v["reason"])}</p><p><b>{escape(status)}</b> · {escape(v["action"])}</p><details><summary>Evidence: zero-based row positions</summary><p class="positions">{escape(positions)}</p>{detail}</details></article>')
    steps=breakdown(df,metric,findings,selected)
    table=steps.to_html(index=False,escape=True,float_format=lambda x:f'{x:,.2f}',border=0) if len(steps) else '<p>No proposed corrections selected.</p>'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>DataGuard audit</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f3f6f8;color:#132c40;font:16px/1.55 system-ui,sans-serif}}main{{max-width:1120px;margin:auto;padding:36px 22px}}header{{border-radius:18px;background:#102a3d;color:white;padding:28px}}header p{{color:#c7dfdf}}h1,h2,h3,p{{margin:0 0 10px}}h1{{font-size:32px}}h2{{margin:32px 0 14px}}small{{color:#436172}}.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px;margin:18px 0}}.tile,article,.table{{background:white;border:1px solid #d9e3ea;border-radius:12px;padding:16px}}strong{{display:block;font-size:23px;font-variant-numeric:tabular-nums}}article{{margin-bottom:12px}}.heading{{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}}.heading span{{background:#e0f3ee;color:#16594d;padding:3px 10px;border-radius:8px;font-size:13px}}.positions{{overflow-wrap:anywhere}}summary{{cursor:pointer;color:#16594d}}.table{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;text-align:left}}th,td{{padding:12px;border-bottom:1px solid #d9e3ea;white-space:normal}}th{{background:#edf4f6}}footer{{margin:24px 0;color:#436172}}@media print{{body{{background:white}}main{{padding:0}}article,.tile{{break-inside:avoid}}header{{color:#132c40;background:white}}header p{{color:#132c40}}}}
</style></head><body><main><header><h1>DataGuard | Audit report</h1><p>Metric: {escape(str(metric))} · {len(df):,} records · {len(findings)} finding categories</p></header>
<div class="tiles">{tiles}</div><p>Scenario only. Original data preserved. Non-numeric metric values are omitted from totals. Review assumptions before acting.</p>
<h2>Decision impact breakdown</h2><div class="table">{table}</div><h2>Evidence and review actions</h2>{''.join(sections) or '<p>No findings.</p>'}<footer>DataGuard v1.1 · Incremental effects use exclusion-first order. Anomalies are not confirmed errors.</footer></main></body></html>'''
