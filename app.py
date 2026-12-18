import csv,io,json,os,re,sqlite3
from pathlib import Path
from fastapi import FastAPI,HTTPException,Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import requests
from datetime import datetime, timezone
from engine import *
BASE=Path(__file__).parent; DB=Path(os.environ.get('ALPHA_DB',BASE/'alpha.db'))
from contextlib import asynccontextmanager
from threading import Thread
from market import MarketFeed

@asynccontextmanager
async def lifespan(app):
    feed = MarketFeed(DB)
    app.state.market = feed
    worker = Thread(target=feed.run, daemon=True)
    worker.start()
    try:
        yield
    finally:
        feed.stop.set()

app=FastAPI(title='AlphaForge', lifespan=lifespan)

@app.get('/api/market')
def market(known:str=''):
    return app.state.market.read(known)

@app.post('/api/market/refresh')
def refresh_market():
    app.state.market.sync()
    return app.state.market.read()


def db():
 c=sqlite3.connect(DB);c.execute('create table if not exists stocks (isin text primary key, data text)');c.execute('create table if not exists queries (sector text,strategy text,query text,primary key(sector,strategy))');c.execute('create table if not exists watch (isin text primary key)');return c
@app.get('/api/config')
def config():return {'sectors':SECTORS,'fields':sorted(FIELDS),'weights':WEIGHTS,'profiles':{s:list(profile(s)) for s in SECTORS}}
@app.get('/api/query')
def get_query(sector:str,strategy:str='balanced'):
 if sector not in SECTORS or strategy not in ('strict','balanced','emerging'):raise HTTPException(400,'Invalid sector or strategy')
 with db() as c: v=c.execute('select query from queries where sector=? and strategy=?',(sector,strategy)).fetchone()
 return {'query':v[0] if v else query(sector,strategy),'default':query(sector,strategy)}
@app.post('/api/query')
def save_query(payload:dict):
 s,t,q=payload.get('sector'),payload.get('strategy'),payload.get('query','')
 if s not in SECTORS or t not in ('strict','balanced','emerging'):raise HTTPException(400,'Invalid sector or strategy')
 if not isinstance(q,str) or len(q)>10000:raise HTTPException(400,"Invalid expression length")
 try:parse(q)
 except ValueError as e:raise HTTPException(400,str(e))
 with db() as c:c.execute('insert or replace into queries values (?,?,?)',(s,t,q))
 return {'saved':True}

ISIN = re.compile(r'IN[A-Z0-9]{10}')
META = {'isin','name','sector','board','as_of','fy_end','source_url','reviewed','risk_gate','demo'}
TEMPLATE = (BASE/'static/template.csv').read_text().strip().split(',')
NUMERIC = set(TEMPLATE) - META

def validate_row(row):
 if not ISIN.fullmatch(row['isin']): return 'Expected a 12-character Indian ISIN'
 if not row['name']: return 'Missing company name'
 if row['sector'] not in SECTORS: return 'Unknown sector. Copy an exact industry name from Data sources'
 if row.get('demo','').lower() not in ('','no','false','0'): return 'Demo rows cannot be imported'
 for key in ('as_of','fy_end'):
  if row.get(key):
   try: value=date.fromisoformat(row[key])
   except ValueError: return f'{key} must use YYYY-MM-DD'
   if value.isoformat()!=row[key]:return f'{key} must use YYYY-MM-DD'
 if row.get('as_of') and row.get('fy_end') and row['fy_end']>row['as_of']: return 'FY end falls after the record date'
 for key in row.keys() & NUMERIC:
  if not row[key]:continue
  n=number(row[key])
  if n is None or abs(n)>1e30 or (n and abs(n)<1e-30):return f'Invalid number in {key}'
  if key in ASSESS.values() and not 0<=n<=100:return f'{key} must be 0–100'
 return None

@app.post('/api/import')
async def ingest(request:Request, preview:bool=False):
 raw=await request.body()
 if len(raw)>10_000_000:raise HTTPException(413,'CSV exceeds 10 MB')
 errors=[]; good={}
 try:
  reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
  headers=[ALIASES.get(k.strip(),k.strip()) for k in (reader.fieldnames or [])]
  if not {'isin','name','sector'}<=set(headers):raise HTTPException(400,'CSV needs isin, name and sector columns')
  if len(set(headers))!=len(headers) or '' in headers:raise HTTPException(400,'Duplicate or blank column name')
  reader.fieldnames=headers
  for i,row in enumerate(reader,2):
   if None in row or None in row.values():
    errors.append(f'Row {i}: column count differs from header')
    continue
   row={k:v.strip() for k,v in row.items()}
   row['isin']=row['isin'].upper()
   issue=validate_row(row)
   if row['isin'] in good:issue='Duplicate ISIN '+row['isin']
   if issue:errors.append(f'Row {i}: {issue}')
   else:good[row['isin']]=row
 except (UnicodeError,csv.Error):raise HTTPException(400,'Invalid UTF-8 CSV or quoting')
 if errors:raise HTTPException(400,{'errors':errors[:30],'message':'Import stopped. No rows saved.'})
 if not good:raise HTTPException(400,'CSV contains no records')
 with db() as c:
  if preview:
   existing={r[0] for r in c.execute('select isin from stocks')}
   return {'total':len(good),'replacements':len(existing & good.keys()),
           'sample':[dict(isin=k,name=r['name'],sector=r['sector'],replace=k in existing) for k,r in list(good.items())[:5]]}
  c.executemany('insert or replace into stocks values (?,?)',((k,json.dumps(r)) for k,r in good.items()))
 return {'imported':len(good)}
def demo_rows():
 for j,s in enumerate(SECTORS):
  for i in range(3):
   r={'isin':f'DEMO{j:03}{i}','name':f'Illustrative {s} {chr(65+i)}','sector':s,'market_cap':2400+i*1600,'price':100,'fair_value':145-i*10,'risk_gate':'clear' if i<2 else 'reject','reviewed':'yes','source_url':'DEMO ONLY','as_of':'2026-12-17','fy_end':'2026-03-31','demo':'yes','pe':20,'pat':120,'shares':24}
   for k,(op,*v) in profile(s).items():r[k]=v[0]+(2 if op.startswith('>') else -0.2) if op!='<=' else 0
   for k in ASSESS.values():r[k]=90-i*10
   for k,start in [('revenue',300),('profit',50),('eps',5)]:
    for n in range(4):r[f'{k}_y{n}']=round(start*(1.32 if i==0 else 1.20)**n,4)
   yield r
@app.get('/api/rank')
def rank(sector:str='all',strategy:str='balanced',demo:bool=False,search:str='',saved:bool=False,offset:int=0):
 if sector!='all' and sector not in SECTORS:raise HTTPException(400,'Unknown sector')
 if strategy not in ('strict','balanced','emerging'):raise HTTPException(400,'Unknown strategy')
 with db() as c:
  watched={r[0] for r in c.execute('select isin from watch')}
  rows=list(demo_rows()) if demo else [json.loads(x[0]) for x in c.execute('select data from stocks')]; qs={(s,t):q for s,t,q in c.execute('select * from queries')}
 term=search.strip().casefold()
 rows=[r for r in rows if (not saved or r['isin'] in watched) and term in (r['name']+' '+r['isin']).casefold()]
 offset=max(0,offset)
 results=[evaluate(r,strategy,qs.get((r['sector'],strategy))) for r in rows if sector=='all' or r['sector']==sector]; results.sort(key=lambda x:(x['eligible'],x['score'],x['coverage']),reverse=True)
 limit=100 if sector=='all' else 10
 review_offset=offset*100//limit
 qualified=[x for x in results if x['eligible']]
 review=[x for x in results if not x['eligible']]
 return {'eligible':qualified[offset:offset+limit] if not offset or sector!='all' or saved else [],
         'review':review[review_offset:review_offset+100],
         'more':len(review)>review_offset+100 or ((saved or sector!='all') and len(qualified)>offset+limit),
         'watched':list(watched),'count':len(results),'qualified':sum(x['eligible'] for x in results),'demo':demo}
@app.get('/api/watch')
def watch():
 with db() as c:return [x[0] for x in c.execute('select isin from watch')]
@app.post('/api/watch')
def toggle(p:dict):
 isin=p.get('isin','')
 if not isinstance(isin,str) or not (ISIN.fullmatch(isin) or re.fullmatch(r'DEMO[0-9]{4}',isin)):raise HTTPException(400,'Invalid ISIN')
 with db() as c:
  if c.execute('select 1 from watch where isin=?',(isin,)).fetchone():c.execute('delete from watch where isin=?',(isin,));return {'saved':False}
  c.execute('insert into watch values (?)',(isin,));return {'saved':True}
@app.post('/api/scenario')
def calc(p:dict):
 try:return scenario(**{k:float(p[k]) for k in ['pat','shares','price','growth','exit_pe','dilution','years']})
 except (ValueError,KeyError,TypeError,ArithmeticError) as e:raise HTTPException(400,str(e))
@app.post('/api/dcf')
def calc_dcf(p:dict):
 try:return dcf(**{k:float(p[k]) for k in ['fcf','growth','wacc','terminal_growth','net_debt','shares','years']})
 except (ValueError,KeyError,TypeError,ArithmeticError) as e:raise HTTPException(400,str(e))
@app.get('/api/provider/status')
def provider_status():return {'upstox_configured':bool(os.getenv('UPSTOX_ACCESS_TOKEN')),'mode':'Raw read only; review and map data before importing','screener':'CSV export; no official API'}

@app.get('/api/quote/{isin}')
def quote(isin:str):
 isin=isin.strip().upper()
 if not ISIN.fullmatch(isin):raise HTTPException(400,'Enter a 12-character Indian ISIN')
 token=os.getenv('UPSTOX_ACCESS_TOKEN')
 if not token:raise HTTPException(503,'Configure UPSTOX_ACCESS_TOKEN and restart AlphaForge')
 key='NSE_EQ|'+isin
 try:
  response=requests.get('https://api.upstox.com/v3/market-quote/ltp',
    params={'instrument_key':key},headers={'Authorization':'Bearer '+token,'Accept':'application/json'},timeout=10)
  if response.status_code in (401,403):raise HTTPException(502,'Check Upstox permissions or renew your access token')
  response.raise_for_status()
  data=response.json()['data']
  if not isinstance(data,dict):raise ValueError
  if not data:raise HTTPException(404,'No NSE quote found for this ISIN')
  if len(data)!=1:raise ValueError
  symbol,item=next(iter(data.items()))
  if item.get('instrument_token')!=key:raise ValueError
  price=number(item['last_price'])
  if price is None or price<=0:raise ValueError
  return dict(symbol=symbol,isin=isin,price=price,previous_close=number(item.get('cp')),
              retrieved=datetime.now(timezone.utc).isoformat())
 except (requests.RequestException,ValueError,TypeError,KeyError,AttributeError):
  raise HTTPException(502,'Unable to retrieve a valid Upstox quote. Check the ISIN or retry later.')

@app.get('/api/provider/upstox/{isin}/{kind}')
def provider(isin:str,kind:str):
 if not re.fullmatch(r'IN[A-Z0-9]{10}',isin) or kind not in ('income-statement','balance-sheet','cash-flow'):raise HTTPException(400,'Invalid input')
 token=os.getenv('UPSTOX_ACCESS_TOKEN')
 if not token:raise HTTPException(503,'Set UPSTOX_ACCESS_TOKEN on server; no live data connected')
 url=f'https://api.upstox.com/v2/fundamentals/{isin}/{kind}'
 try:
  resp=requests.get(url,headers={'Authorization':'Bearer '+token,'Accept':'application/json'},params={'type':'consolidated'},timeout=20);resp.raise_for_status();return {'source':url,'retrieved':date.today().isoformat(),'raw':resp.json()}
 except requests.RequestException as e:raise HTTPException(502,'Upstox request failed; check token, access and endpoint documentation')
@app.get('/')
def index():return FileResponse(BASE/'static/index.html')
app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')

import analyst

@app.get('/api/analysis/status')
def analysis_status():
    return {'configured':bool(os.getenv('OPENAI_API_KEY')), 'model':analyst.MODEL}

@app.post('/api/analysis')
def analyze_selection(payload:dict, request:Request):
    origin = request.headers.get('origin')
    if (request.url.hostname not in ('127.0.0.1','localhost','testserver')
            or (origin and origin != str(request.base_url).rstrip('/'))
            or request.headers.get('content-type','').split(';')[0]!='application/json'):
        raise HTTPException(403, 'Use the local dashboard.')
    screen = analyst.save_screen(DB, app.state.market.read(), payload)
    if payload.get('use_ai') is True:
        return analyst.analyze(screen)
    return {'summary':analyst.summarize(screen['rows']), 'day':screen['day']}
