"""UCI Online Retail: aggregate positive sales; do not publish customer-level data."""
from pathlib import Path
import argparse
import pandas as pd

ROOT = Path(__file__).resolve().parent
def analyze(raw):
    qty = pd.to_numeric(raw.Quantity, errors='coerce')
    price = pd.to_numeric(raw.UnitPrice, errors='coerce')
    dates = pd.to_datetime(raw.InvoiceDate, errors='coerce')
    invoice = raw.InvoiceNo.astype('string').str.strip()
    sku = raw.StockCode.astype('string').str.strip()
    valid = (qty.gt(0) & price.gt(0) & dates.notna() & invoice.notna() &
             invoice.ne('') & ~invoice.str.upper().str.startswith('C', na=True) &
             sku.notna() & sku.ne('')).fillna(False)
    sales = pd.DataFrame({'month':dates.dt.strftime('%Y-%m'), 'sku':sku,
                          'units':qty, 'gross_gbp':qty*price}).loc[valid].copy()
    if sales.empty:
        raise ValueError('No positive sales lines found.')
    monthly = sales.groupby('month',as_index=False).agg(units=('units','sum'), gross_gbp=('gross_gbp','sum'), lines=('sku','size'))
    products = sales.groupby('sku',as_index=False).agg(units=('units','sum'),gross_gbp=('gross_gbp','sum')).sort_values(['gross_gbp','sku'],ascending=[False,True])
    total = products.gross_gbp.sum()
    products['share_pct'] = products.gross_gbp/total*100
    products['cumulative_pct'] = products.share_pct.cumsum()
    prior = products.cumulative_pct-products.share_pct
    products['class'] = 'C'
    products.loc[prior<95,'class']='B'
    products.loc[prior<80,'class']='A'
    return sales,monthly,products

def main():
    p = argparse.ArgumentParser()
    p.add_argument('input', type=Path, help='Path to UCI Online Retail.xlsx')
    args=p.parse_args()
    raw=pd.read_excel(args.input,engine='openpyxl',usecols=['InvoiceNo','StockCode','Quantity','InvoiceDate','UnitPrice'])
    sales,monthly,products=analyze(raw)
    group=products.groupby('class',as_index=False).agg(codes=('sku','size'),gross_gbp=('gross_gbp','sum'))
    group['revenue_share_pct']=group.gross_gbp/products.gross_gbp.sum()*100
    monthly.to_csv(ROOT/'retail_monthly.csv',index=False,float_format='%.2f')
    group.to_csv(ROOT/'retail_abc.csv',index=False,float_format='%.2f')
    # Last month is incomplete; exclude it from peak comparison.
    complete=monthly[monthly.month!='2011-12']
    peak=complete.loc[complete.gross_gbp.idxmax()]
    a=group[group['class']=='A'].iloc[0]
    bars=''.join(f'<div class="barrow"><span>{r.month}</span><div class="track"><div style="width:{100*r.gross_gbp/monthly.gross_gbp.max():.2f}%"></div></div><b>£{r.gross_gbp:,.0f}</b></div>' for r in monthly.itertuples())
    def table(df):
        return df.to_html(index=False,escape=True,border=0,float_format=lambda x:f'{x:,.2f}')
    out=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Retail Demand Analysis</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#edf3f5;color:#1b2b3b;font:15px/1.6 system-ui,sans-serif}}main{{max-width:1080px;margin:auto;padding:28px}}nav{{display:flex;gap:20px;flex-wrap:wrap;margin-bottom:20px}}a{{color:#087f83}}header{{background:#143e55;color:white;padding:28px;border-radius:16px}}h1{{font-size:clamp(25px,4vw,38px);line-height:1.15;margin:0 0 10px}}header p{{margin:0;color:#d6e7ee}}.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin-top:20px}}article,section{{background:white;border:1px solid #dce6eb;border-radius:12px;padding:20px}}strong{{display:block;font-size:25px;letter-spacing:-.5px}}small,.muted{{color:#657785}}section{{margin-top:16px;overflow:auto}}h2{{font-size:20px;margin:0 0 10px}}.barrow{{display:grid;grid-template-columns:80px 1fr 100px;gap:12px;align-items:center;margin:12px 0;font-size:13px}}.track{{height:14px;background:#edf3f5;border-radius:6px;overflow:hidden}}.track div{{height:100%;background:#087f83}}table{{width:100%;border-collapse:collapse;text-align:left;font-size:13px;white-space:nowrap}}th,td{{padding:10px;border-bottom:1px solid #dce6eb;text-align:left}}@media(max-width:600px){{main{{padding:14px}}.barrow{{grid-template-columns:65px 1fr 80px}}}}
    </style></head><body><main><nav><a href="index.html">← Dashboard</a><a href="analytics.html">SQL report</a><a href="analyze_retail.py">Python source</a></nav><header><h1>Retail Demand Analysis</h1><p>Real-world public dataset · UK-based online retailer · December 2010–December 2011</p></header><div class="kpis">
    <article><small>Transaction lines included</small><strong>{len(sales):,}</strong></article><article><small>Gross positive sales (GBP)</small><strong>£{sales.gross_gbp.sum():,.0f}</strong></article><article><small>Distinct stock codes</small><strong>{len(products):,}</strong></article></div>
    <section><h2>Monthly sales activity</h2><p class="muted">Positive transaction value, before returns. December 2011 is partial (through 9 December).</p>{bars}<p><b>Planning insight:</b> {peak.month} had the highest positive sales among complete months in this dataset (£{peak.gross_gbp:,.0f}). Explore seasonality before forecasting; one year is insufficient to establish a recurring pattern.</p></section>
    <section><h2>ABC prioritisation by gross sales value</h2>{table(group)}<p>Class A includes {int(a.codes):,} of {len(products):,} codes and accounts for {a.revenue_share_pct:.1f}% of positive sales value. Review high-value codes first, alongside demand variability, margins and lead times. ABC is based on sales, not cost or stock criticality.</p></section>
    <section><h2>Source and methodology</h2><p>{len(raw):,} original lines; {len(raw)-len(sales):,} excluded by the positive quantity, price, valid date, invoice and stock-code rules. Cancelled invoices are excluded. Identical rows are retained because distinct order lines can share field values. Non-merchandise stock codes may be present. No customer identifiers are published.</p><p>ABC classes use cumulative positive sales value thresholds of 80% and 95%; the code crossing each boundary stays in the preceding class. Sales value excludes returns and is not net revenue. The data has no inventory balance, supplier, or delivery service measurements.</p><p>Source: Chen, D. (2015). <a href="https://doi.org/10.24432/C5BW33">Online Retail</a> [Dataset]. UCI Machine Learning Repository. CC BY 4.0. Aggregates: <a href="retail_monthly.csv">monthly CSV</a> · <a href="retail_abc.csv">ABC CSV</a>.</p></section></main></body></html>"""
    (ROOT/'retail.html').write_text(out,encoding='utf-8')
    print(f'{len(raw)=} {len(sales)=} gross GBP={sales.gross_gbp.sum():,.2f}\n{group.to_string(index=False)}\nPeak: {peak.month}')

if __name__=='__main__':
    main()
