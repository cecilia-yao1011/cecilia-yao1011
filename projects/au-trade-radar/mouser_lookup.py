"""Local-only, on-demand Mouser search. No vendor data caching or background polling."""
import argparse
import getpass
import json
import os
import urllib.request
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError

BASE = "https://api.mouser.com/api/v1/search/"
PORT = 8766

class LookupError(Exception):
    pass

def request_for(mode, term, key):
    term = term.strip()
    if mode not in ("keyword", "partnumber") or not 3 <= len(term) <= 100:
        raise LookupError("Choose keyword or part number (3–100 characters).")
    if not key or key == "YOUR_KEY":
        raise LookupError("A valid Mouser Search API key is required.")
    if mode == "keyword":
        body = {"SearchByKeywordRequest":{"keyword":term,"records":10,"startingRecord":0,"searchOptions":"None","searchWithYourSignUpLanguage":"false"}}
    else:
        # Retain the original MPN; never query multiple part numbers automatically.
        if "|" in term or len(term)>40:
            raise LookupError("Please enter one Mouser part number (3–40 characters).")
        body = {"SearchByPartRequest":{"mouserPartNumber":term,"partSearchOptions":"None"}}
    return urllib.request.Request(BASE+mode+"?"+urllib.parse.urlencode({"apiKey":key}),
                                  data=json.dumps(body).encode(),method="POST",
                                  headers={"Content-Type":"application/json","Accept":"application/json","User-Agent":"AU Trade Radar local lookup/1.0"})

def lookup(mode, term, key, opener=urllib.request.urlopen):
    req = request_for(mode,term,key)
    try:
        with opener(req,timeout=20) as response:
            raw=json.loads(response.read(2_000_000))
    except HTTPError as e:
        raise LookupError({401:"Authorization failed.",403:"Access denied.",429:"Rate limit reached. Try later."}.get(e.code,"Mouser service returned an HTTP error.")) from None
    except (URLError,TimeoutError,ValueError,OSError):
        raise LookupError("Mouser cannot be reached or returned an invalid response.") from None
    if not isinstance(raw,dict) or raw.get("Errors"):
        raise LookupError("Mouser rejected this request; check key and search terms.")
    results=raw.get("SearchResults")
    if not isinstance(results,dict) or not isinstance(results.get("Parts"),list):
        raise LookupError("Unexpected Mouser response.")
    # Display source fields as returned. Do not store or output raw API response to logs.
    return {"parts":results["Parts"][:10]}

HTML = """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AU Trade Radar · Mouser Live Lookup</title>
<style>body{margin:0;background:#0c1320;color:#e9f0f7;font:15px/1.6 system-ui,sans-serif}main{max-width:1080px;margin:40px auto;padding:20px}h1{font-size:30px;margin:0}a{color:#5de1c7}p{color:#a8b9cc}form{display:flex;gap:8px;flex-wrap:wrap;background:#141f30;padding:20px;border-radius:12px}input,select,button{font:inherit;padding:11px;border:1px solid #293a50;border-radius:8px;background:#18263b;color:white}input{flex:1;min-width:140px}button{cursor:pointer;background:#356a64}article{margin:12px 0;padding:18px;border-radius:10px;background:#141f30}h2{font-size:18px;margin:0}small{color:#a8b9cc}.fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:8px}b{display:block;color:#ccece5}.status{color:#e8c47d}</style>
<main><h1>元器件实时报价查询</h1><p>Mouser Search API · 澳大利亚采购研究 · 仅在本机按需查询，不保存、不后台抓取、不下单。</p><form id="form"><select id="mode" aria-label="Search type"><option value="keyword">Keyword / manufacturer part number</option><option value="partnumber">Mouser part number</option></select><input id="term" required minlength="3" maxlength="100" placeholder="例如 STM32F103C8T6" autocomplete="off"><button id="go">实时查询</button></form><p class="status" id="status">请输入型号，结果使用 Mouser 原始货币及价格阶梯显示。</p><div id="results"></div><p>Source: <a href="https://au.mouser.com/" target="_blank" rel="noopener noreferrer">Mouser Electronics</a> — data display subject to <a href="https://au.mouser.com/en/apiterms/">API terms</a>.</p></main>
<script>
const $=id=>document.getElementById(id);
function add(parent,tag,text){let e=document.createElement(tag);e.textContent=text;parent.append(e);return e;}
function link(parent,label,url){try{let u=new URL(url);if(u.protocol!=='https:')return;let a=add(parent,'a',label);a.href=u.href;a.target='_blank';a.rel='noopener noreferrer';}catch{}}
$('form').addEventListener('submit',async e=>{e.preventDefault();$('go').disabled=true;$('results').replaceChildren();$('status').textContent='正在请求 Mouser…';
try{let r=await fetch('/search',{method:'POST',headers:{'Content-Type':'application/json'},cache:'no-store',body:JSON.stringify({mode:$('mode').value,term:$('term').value})});let d=await r.json();if(!r.ok)throw new Error(d.error||'查询失败');$('status').textContent='查询完成 · 显示 '+d.parts.length+' 个结果 · '+new Date().toLocaleString('en-AU');for(const p of d.parts){let a=add($('results'),'article','');add(a,'h2',p.ManufacturerPartNumber||p.MouserPartNumber||'—');add(a,'p',p.Description||'');let fields=add(a,'div','');fields.className='fields';for(let [label,v] of [['Manufacturer',p.Manufacturer],['Mouser part',p.MouserPartNumber],['Availability',p.Availability],['Lead time',p.LeadTime],['Minimum quantity',p.Min],['Lifecycle status',p.LifecycleStatus]]){let b=add(fields,'div','');add(b,'small',label);add(b,'b',String(v??'—'));}if(Array.isArray(p.PriceBreaks)){add(a,'p','Price breaks (source currency): '+p.PriceBreaks.map(x=>x.Quantity+' × '+x.Price+' '+(x.Currency||'')).join(' · '));}link(a,'Mouser product page',p.ProductDetailUrl);add(a,'span','  ');link(a,'Datasheet',p.DataSheetUrl);}}catch(e){$('status').textContent=e.message;}finally{$('go').disabled=false;}});
</script></html>"""

def handler(key, host):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def send(self,status,body,content_type):
            self.send_response(status)
            self.send_header("Content-Type",content_type)
            self.send_header("Cache-Control","no-store, max-age=0")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def respond(self,status,obj):
            self.send(status,json.dumps(obj,ensure_ascii=False).encode(),"application/json; charset=utf-8")
        def do_GET(self):
            if self.headers.get("Host")!=host or self.path!="/":
                self.respond(404,{"error":"Not found."});return
            self.send(200,HTML.encode(),"text/html; charset=utf-8")
        def do_POST(self):
            if self.path!="/search" or self.headers.get("Host")!=host or self.headers.get("Origin")!="http://"+host:
                self.respond(403,{"error":"Local application only."});return
            try:
                length=int(self.headers.get("Content-Length",0))
                if length<1 or length>4096: raise ValueError
                body=json.loads(self.rfile.read(length))
                if not isinstance(body,dict) or not isinstance(body.get("mode"),str) or not isinstance(body.get("term"),str): raise ValueError
                self.respond(200,lookup(body["mode"],body["term"],key))
            except LookupError as e:
                self.respond(400,{"error":str(e)})
            except (ValueError,TypeError):
                self.respond(400,{"error":"Invalid search request."})
    return Handler

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--port",type=int,default=PORT);a=p.parse_args()
    key=os.environ.get("MOUSER_API_KEY") or getpass.getpass("Approved Mouser API key (hidden): ")
    if not key.strip(): raise SystemExit("No API key provided; nothing was sent.")
    host=f"127.0.0.1:{a.port}"
    print(f"Open http://{host} in your browser. Ctrl+C stops the local server.")
    with ThreadingHTTPServer(("127.0.0.1",a.port),handler(key.strip(),host)) as server:
        server.serve_forever()
if __name__=="__main__": main()
