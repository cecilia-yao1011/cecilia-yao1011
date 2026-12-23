"""Validate simulated input, compute auditable SQLite KPIs and publish a static report."""
from pathlib import Path
import html
import sqlite3
import re
import pandas as pd

ROOT = Path(__file__).resolve().parent
ORDER_NUM = ['ordered_qty','fulfilled_qty','promised_days','actual_days']
STOCK_NUM = ['on_hand','avg_daily_demand','lead_time_days','safety_stock','reorder_point']

def validate(raw, kind):
    """Remove exact duplicate rows; quarantine all remaining conflicting keys and invalid rows."""
    key, nums, labels = (
        ('order_id', ORDER_NUM, ['order_id','category','supplier','region'])
        if kind == 'orders' else ('sku', STOCK_NUM, ['sku','category','supplier'])
    )
    required = labels + nums + (['date'] if kind == 'orders' else [])
    missing = set(required) - set(raw.columns)
    if missing:
        raise ValueError(f'Missing columns: {sorted(missing)}')
    frame = raw[required].copy()
    for name in labels:
        frame[name] = frame[name].astype('string').str.strip()
    before = len(frame)
    frame = frame.drop_duplicates().copy()
    duplicates = before - len(frame)
    valid = ~frame[key].duplicated(keep=False)
    for name in labels:
        valid &= frame[name].notna() & frame[name].ne('').fillna(False)
    for name in nums:
        frame[name] = pd.to_numeric(frame[name], errors='coerce')
        valid &= frame[name].notna() & frame[name].mod(1).eq(0) & frame[name].ge(0)
    if kind == 'orders':
        dates = pd.to_datetime(frame['date'], format='%Y-%m-%d', errors='coerce')
        valid &= dates.notna() & frame.ordered_qty.gt(0) & frame.fulfilled_qty.le(frame.ordered_qty) & frame.promised_days.gt(0) & frame.actual_days.gt(0)
        frame['date'] = dates.dt.strftime('%Y-%m-%d')
    else:
        valid &= frame.avg_daily_demand.gt(0) & frame.lead_time_days.gt(0) & frame.reorder_point.eq(frame.avg_daily_demand * frame.lead_time_days + frame.safety_stock)
    clean = frame.loc[valid.fillna(False)].copy()
    clean[nums] = clean[nums].astype('int64')
    return clean, {'Dataset':kind, 'Raw rows':before, 'Exact duplicates':duplicates, 'Quarantined':len(frame)-len(clean), 'Accepted':len(clean)}

def compute(orders, stock):
    if orders.empty or stock.empty:
        raise ValueError('Both datasets require at least one valid record.')
    with sqlite3.connect(':memory:') as db:
        orders.to_sql('orders',db,index=False)
        stock.to_sql('inventory',db,index=False)
        parts = re.split(r'^-- QUERY: (\w+)\s*$', (ROOT/'queries.sql').read_text(), flags=re.M)
        return {parts[i]:pd.read_sql_query(parts[i+1],db) for i in range(1,len(parts),2)}

def table(df, percent=()):
    view = df.copy()
    for col in percent:
        view[col] = view[col].map(lambda x:f'{x:.1f}%')
    return view.to_html(index=False, escape=True, border=0, classes='data')

def report(results, audit):
    m = results['overall'].iloc[0]
    suppliers = results['suppliers']
    eligible = suppliers[suppliers.orders >= 20]
    stock = results['stock']
    risks = stock[stock.status=='Review']
    late = int(suppliers.late.sum())
    failure = int(m.orders - results['exceptions'].loc[results['exceptions'].outcome=='On time and in full','orders'].sum())
    focus = 'No supplier has at least 20 orders.' if eligible.empty else f"{html.escape(eligible.iloc[0].supplier)} has the lowest OTIF among suppliers with at least 20 orders ({eligible.iloc[0].otif:.1f}%; n={eligible.iloc[0].orders}). Investigate lead-time assumptions and dispatch reliability."
    stock_note = 'No stock alerts.' if risks.empty else f'{len(risks)} of {len(stock)} SKUs are at or below the reorder point. Review {html.escape(risks.iloc[0].sku)} first (largest buffer shortfall, {int(risks.iloc[0].buffer_units)} units relative to threshold).'
    cards = ''.join(f'<article><small>{label}</small><strong>{value}</strong></article>' for label,value in [('Orders',int(m.orders)),('On-time',f'{m.on_time:.1f}%'),('OTIF',f'{m.otif:.1f}%'),('Unit fill rate',f'{m.fill_rate:.1f}%'),('Avg delivery',f'{m.avg_days:.1f} days')])
    bars = ''.join(f'<div class="barrow"><span>{html.escape(r.supplier)}</span><div class="track"><div style="width:{r.otif}%"></div></div><b>{r.otif:.1f}%</b></div>' for r in suppliers.itertuples())
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Supply Chain Analytics | SQL Report</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#edf3f5;color:#1b2b3b;font:15px/1.6 system-ui,sans-serif}}main{{max-width:1120px;margin:auto;padding:28px}}nav{{display:flex;gap:20px;flex-wrap:wrap;margin-bottom:20px}}a{{color:#087f83}}header{{background:#143e55;color:#fff;padding:28px;border-radius:16px}}header p{{color:#d6e7ee;margin:0}}h1{{font-size:clamp(25px,4vw,38px);line-height:1.15;margin:0 0 12px}}h2{{font-size:20px;margin:0 0 10px}}.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;margin-top:20px}}article,section{{background:#fff;border:1px solid #dce6eb;border-radius:12px;padding:20px}}small{{color:#657785}}strong{{display:block;font-size:27px;letter-spacing:-1px}}section{{margin-top:16px;overflow:auto}}table{{width:100%;border-collapse:collapse;font-size:13px;white-space:nowrap;text-align:left}}th,td{{padding:10px;border-bottom:1px solid #dce6eb;text-align:left}}th{{color:#657785}}.barrow{{display:grid;grid-template-columns:130px 1fr 65px;align-items:center;gap:12px;margin:12px 0;font-size:13px}}.track{{height:12px;background:#edf3f5;border-radius:8px;overflow:hidden}}.track div{{height:100%;background:#087f83}}.muted{{color:#657785}}li{{margin:10px 0}}footer{{margin-top:20px;color:#657785}}@media(max-width:600px){{main{{padding:14px}}.barrow{{grid-template-columns:100px 1fr 55px}}}}
    </style></head><body><main><nav><a href="index.html">← Interactive dashboard</a><a href="queries.sql">SQL queries</a><a href="analytics.py">Python pipeline</a></nav><header><h1>Supply Chain Analytics</h1><p>Python · Pandas · SQLite | Full dataset report · Synthetic data only</p></header><div class="kpis">{cards}</div>
    <section><h2>Decision brief</h2><ol><li><b>Service reliability:</b> {late} of {failure} OTIF-failing orders were late. Compare delivery delay with quantity shortages; this is descriptive, not a causal attribution.</li><li><b>Supplier focus:</b> {focus}</li><li><b>Inventory:</b> {stock_note} Reorder alerts are not purchase quantities.</li></ol></section>
    <section><h2>Supplier service performance</h2><p class="muted">OTIF by supplier; the table retains sample sizes and delay evidence.</p>{bars}{table(suppliers, ['on_time','otif','fill_rate'])}</section>
    <section><h2>Why orders miss OTIF</h2><p class="muted">Mutually exclusive outcomes, one row per order.</p>{table(results['exceptions'])}</section>
    <section><h2>Monthly trend</h2>{table(results['monthly'], ['otif','on_time'])}</section>
    <section><h2>Replenishment review</h2>{table(stock)}</section>
    <section><h2>Data quality and reproducibility</h2><p>CSV → Pandas validation → SQLite SQL → HTML report. Exact duplicates are removed; invalid records and conflicting IDs are excluded. This report covers all accepted rows, not dashboard filters.</p>{table(pd.DataFrame(audit))}<p class="muted">The dataset was generated for an illustrative scenario. No commercial performance, costs, or causal effects are inferred.</p></section>
    <footer>Portfolio case study · Rebuild with <code>python analytics.py</code></footer></main></body></html>"""

def main():
    orders, a = validate(pd.read_csv(ROOT/'orders.csv'), 'orders')
    stock, b = validate(pd.read_csv(ROOT/'inventory.csv'), 'inventory')
    result = compute(orders, stock)
    (ROOT/'analytics.html').write_text(report(result,[a,b]),encoding='utf-8')
    print(result['overall'].to_string(index=False))
    print(pd.DataFrame([a,b]).to_string(index=False))

if __name__ == '__main__':
    main()
