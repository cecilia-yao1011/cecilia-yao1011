"""AU Trade Radar. Public data only. No synthetic observations."""
import html
import argparse, datetime as dt, io, json, math, re, time, urllib.request, urllib.parse
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.error import HTTPError
import openpyxl
ROOT=Path(__file__).resolve().parent
CAT=json.loads((ROOT/'catalog.json').read_text())
ABS='https://www.abs.gov.au/statistics/economy/international-trade/international-trade-goods/latest-release'
CER='https://cer.gov.au/markets/reports-and-data/small-scale-installation-postcode-data'
RSS='https://trends.google.com/trending/rss?geo=AU'
UN='https://comtradeapi.un.org/public/v1/preview/C/M/HS'
def now(): return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'AUTradeRadar/1.0 (public educational portfolio)','Accept':'*/*'}),timeout=35) as r:
                return r.read()
        except HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt==2: raise
            time.sleep(3*(attempt+1))
def shift(month,n):
    y,m=map(int,month.split('-')); a=y*12+m-1+n
    return f'{a//12:04}-{a%12+1:02}'
def forecast(points):
    """Seasonal naive vs rolling three-month mean, expanding-window 1-step WAPE."""
    if len(points)<24 or any(shift(points[i-1]['month'],1)!=points[i]['month'] for i in range(1,len(points))):
        return None
    y=[p['value'] for p in points]
    def pred(seq,kind,h=1):
        return seq[-12+(h-1)] if kind=='Seasonal naive' else sum(seq[-3:])/3
    test=range(max(12,len(y)-12),len(y))
    kinds=['Seasonal naive','Trailing 3-month mean']
    scores={k:sum(abs(y[i]-pred(y[:i],k)) for i in test)/max(sum(y[i] for i in test),1) for k in kinds}
    best=min(scores,key=scores.get); residual=sorted(abs(y[i]-pred(y[:i],best)) for i in test)
    err=residual[math.ceil(.8*len(residual))-1]
    return {'model':best,'wape_pct':round(scores[best]*100,1),'backtest_months':len(residual),
            'baseline_wape_pct':round(scores['Seasonal naive']*100,1),
            'points':[{'month':shift(points[-1]['month'],h),'value':round(pred(y,best,h),2),'low':round(max(0,pred(y,best,h)-err),2),'high':round(pred(y,best,h)+err,2)} for h in range(1,4)]}
def parse_abs(blob,url):
    w=openpyxl.load_workbook(io.BytesIO(blob),read_only=True,data_only=True)
    wanted={x['sitc'] for x in CAT}; groups={}
    for sheet in w:
        if not sheet.title.startswith('Data'): continue
        rows=list(sheet.values)
        for i,title in enumerate(rows[0]):
            if not isinstance(title,str) or title[:3] not in wanted: continue
            assert rows[1][i]=='$ Millions' and rows[2][i]=='Original' and rows[4][i]=='Month'
            points=[{'month':r[0].strftime('%Y-%m'),'value':float(r[i])} for r in rows[10:] if isinstance(r[0],dt.datetime) and isinstance(r[i],(int,float)) and math.isfinite(r[i])][-60:]
            groups[title[:3]]={'description':title.strip(' ;'),'series_id':rows[9][i],'history':points,'forecast':forecast(points)}
    if set(groups)!=wanted: raise ValueError('Missing series: '+str(wanted-set(groups)))
    return {'checked_at':now(),'url':url,'period':min(g['history'][-1]['month'] for g in groups.values()),'groups':groups}
def fetch_abs():
    page=get(ABS).decode('utf-8')
    urls=re.findall(r'href=["\']([^"\']*5368013b\.xlsx[^"\']*)["\']',page,re.I)
    if not urls: raise ValueError('ABS Table 13b link not found')
    url=urllib.parse.urljoin(ABS,urls[0])
    return parse_abs(get(url),url)
def parse_rss(blob):
    root=ET.fromstring(blob); items=[]
    if root.find('channel') is None: raise ValueError('RSS channel missing')
    for item in root.findall('./channel/item'):
        title=item.findtext('title','').strip()
        traffic=item.findtext('{https://trends.google.com/trending/rss}approx_traffic','')
        matched=[x['id'] for x in CAT if any(re.search(r'(?<!\w)'+re.escape(k)+r'(?!\w)',title,re.I) for k in x['keywords'])]
        if matched:
            number=re.sub(r'[^0-9]','',traffic)
            items.append({'title':title,'traffic':traffic,'lower_bound':int(number) if number else None,'pub_date':item.findtext('pubDate'),'products':matched})
    return {'checked_at':now(),'total_feed_items':len(root.findall('./channel/item')),'matches':items}
def parse_cer(blob):
    source=blob.decode('utf-8')
    as_of=re.search(r'This data is current as at\s+([^<.]+)',source,re.I)
    if not as_of: raise ValueError('CER publication date missing')
    def table(label):
        match=re.search(re.escape(label)+r'.*?<table\b[^>]*>(.*?)</table>',source,re.I|re.S)
        if not match: raise ValueError('CER table missing: '+label)
        rows=[]
        for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',match[1],re.I|re.S):
            cols=[html.unescape(re.sub(r'<[^>]+>','',t)).strip() for t in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',row,re.I|re.S)]
            if cols: rows.append(cols)
        return rows
    rows=table('Table 8: Small generation unit - Solar batteries')
    states=['ACT','NSW','NT','QLD','SA','TAS','VIC','WA']
    if rows[0]!=['Year',*states,'Total']: raise ValueError('CER state header changed')
    by_year={}
    for r in rows[1:]:
        if re.fullmatch(r'\d{4}\*?',r[0]) and len(r)==10:
            n=[int(i.replace(',','')) if i not in ('-','') else 0 for i in r[1:]]
            if sum(n[:-1])!=n[-1]: raise ValueError('CER totals do not reconcile')
            by_year[r[0].rstrip('*')]={'states':dict(zip(states,n[:-1])),'total':n[-1]}
    if not by_year: raise ValueError('No CER battery observations')
    annual=table('Table 1: Number of small-scale systems installed by year')
    pv={}
    for r in annual[1:]:
        if len(r)==7 and re.fullmatch(r'\d{4}\*?',r[0]) and r[2] not in ('-',''):
            pv[r[0].rstrip('*')]=int(r[2].replace(',',''))
    if not pv: raise ValueError('No CER solar PV observations')
    return {'checked_at':now(),'as_of':as_of[1].strip(),'url':CER,'battery_by_year':by_year,'solar_pv_by_year':pv}
def parse_un(blob,period):
    r=json.loads(blob); result={}
    for row in r['data']:
        if str(row['cmdCode']) not in {x['hs'] for x in CAT}: continue
        if str(row['period'])!=period or row['reporterCode']!=36 or row['partnerCode']!=0 or row['flowCode']!='M': raise ValueError('Unexpected UN dimensions')
        if row['cmdCode'] in result: raise ValueError('Duplicate UN commodity')
        if row['primaryValue'] is not None and math.isfinite(row['primaryValue']):
            result[row['cmdCode']]=round(row['primaryValue'],2)
    if not result: raise ValueError('No UN data for '+period)
    return result
def fetch_un(period):
    query=urllib.parse.urlencode(dict(reporterCode=36,period=period,partnerCode=0,partner2Code=0,cmdCode=','.join(x['hs'] for x in CAT),flowCode='M',customsCode='C00',motCode=0,maxRecords=500))
    return parse_un(get(UN+'?'+query),period)
def main():
    p=argparse.ArgumentParser();p.add_argument('--seed-abs');p.add_argument('--seed-rss');p.add_argument('--seed-un');p.add_argument('--trade',action='store_true');a=p.parse_args()
    file=ROOT/'data.json'; old=json.loads(file.read_text()) if file.exists() else {}
    data={'schema':1,'generated_at':now(),'catalog':CAT,'abs':old.get('abs'),'un':old.get('un'),'trends':old.get('trends'),'cer':old.get('cer'),'errors':dict(old.get('errors',{}))}
    def run(key,fn):
        try:
            data[key]=fn()
            data['errors'].pop(key,None)
        except Exception as e: data['errors'][key]=str(e)[:250];print(key,e)
    run('trends',lambda:parse_rss(Path(a.seed_rss).read_bytes() if a.seed_rss else get(RSS)))
    if a.trade or not data['abs']:
        run('cer',lambda:parse_cer(get(CER)))
        run('abs',lambda:parse_abs(Path(a.seed_abs).read_bytes(),'https://www.abs.gov.au/statistics/economy/international-trade/international-trade-goods/oct-2026/5368013b.xlsx') if a.seed_abs else fetch_abs())
        if data['abs']:
            period=data['abs']['period'].replace('-','')
            def un():
                values=parse_un(Path(a.seed_un).read_bytes(),period) if a.seed_un else fetch_un(period)
                prevmonth=shift(data['abs']['period'],-1).replace('-','')
                previous=None
                try: previous=fetch_un(prevmonth)
                except Exception as e: print('previous UN:',e)
                return {'period':period,'checked_at':now(),'values':values,'previous_period':prevmonth,'previous':previous}
            run('un',un)
    if not data['abs'] and not data['un'] and not data['trends']: raise RuntimeError('No successful source')
    tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False));tmp.replace(file)
    print('Data written:',data['generated_at'], 'errors:',data['errors'])
if __name__=='__main__':main()
