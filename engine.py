import re, math
from datetime import date
GROUPS={
'Defence & aerospace':['Defence and aerospace'], 'Banking':['Private banks','Public banks','Small finance banks'], 'Lending':['NBFC','Housing finance','Microfinance','Gold loans'], 'Insurance':['Life insurance','General insurance'], 'Financial platforms':['Asset management','Stockbrokers','Exchanges and depositories'], 'Software':['IT services','SaaS and software products','AI and digital technology'], 'Pharma':['Pharmaceuticals','Biotechnology'], 'Healthcare':['Hospitals','Diagnostics'], 'Manufacturing':['Capital goods','Electronics manufacturing','Semiconductors','Auto manufacturers','Auto components','EV and batteries','Consumer durables'], 'EPC':['Infrastructure and EPC','Railways','Waste and water management'], 'Power':['Renewable generation','Conventional power','Power transmission'], 'Cyclical':['Oil and gas','Steel and metals','Mining','Commodity chemicals','Cement','Textiles','Sugar and ethanol','Agriculture and fertilisers','Ports and shipping'], 'Consumer':['FMCG','Retail','Jewellery'], 'Real assets':['Real estate','REITs and InvITs'], 'Services':['Telecom','Logistics and warehousing','Airlines','Hotels'], 'Other':['Specialty chemicals','Digital platforms and e-commerce','Diversified conglomerates']}
SECTORS={s:g for g,ss in GROUPS.items() for s in ss}
# metric: (comparison, strict/balanced/emerging target)
PROFILES={
'Defence & aerospace':{'roce':('>',20,18,12),'debt_equity':('<',.5,.8,1),'order_coverage':('>',2,1.5,1),'book_to_bill':('>',1.2,1,1),'cash_conversion':('>',.9,.8,.6)},
'Banking':{'roa':('>',1.2,1,.7),'roe':('>',15,12,10),'gnpa':('<',3,4,5),'nnpa':('<',1,1.5,2),'capital_buffer':('>',3,2,1),'loan_growth':('>',20,15,12)},
'Lending':{'roa':('>',2,1.5,1),'roe':('>',15,14,12),'stage3':('<',3,4,5),'capital_buffer':('>',3,2,1),'aum_growth':('>',25,20,15),'funding_gap':('<=',0,0,0)},
'Insurance':{'solvency_buffer':('>',30,20,10),'premium_growth':('>',20,15,12)},
'Financial platforms':{'roe':('>',20,18,12),'eps_cagr':('>',25,15,10)},
'Software':{'roce':('>',20,18,12),'debt_equity':('<',.3,.5,.8),'cash_conversion':('>',.9,.8,.6),'organic_growth':('>',25,15,12)},
'Pharma':{'roce':('>',18,15,10),'debt_equity':('<',.5,.7,1),'cash_conversion':('>',.9,.8,.6)},
'Healthcare':{'roce':('>',18,15,10),'debt_equity':('<',.6,1,1.5),'cash_conversion':('>',.9,.8,.6)},
'Manufacturing':{'roce':('>',20,15,12),'debt_equity':('<',.5,.8,1),'interest_cover':('>',5,3,2),'cash_conversion':('>',.9,.8,.6)},
'EPC':{'roce':('>',18,15,12),'debt_equity':('<',.8,1,1.5),'interest_cover':('>',5,3,2),'order_coverage':('>',2,1.5,1),'cash_conversion':('>',.8,.7,.5)},
'Power':{'dscr':('>',1.5,1.3,1.2),'project_spread':('>',4,2,1),'interest_cover':('>',3,2,1.5)},
'Cyclical':{'midcycle_roce':('>',18,15,12),'midcycle_leverage':('<',1.5,2,2.5),'interest_cover':('>',5,3,2)},
'Consumer':{'roce':('>',20,18,12),'debt_equity':('<',.5,.8,1),'cash_conversion':('>',.9,.8,.6)},
'Real assets':{'net_debt_equity':('<',.4,.5,.8),'project_spread':('>',4,2,1),'collections_growth':('>',20,15,10)},
'Services':{'roce':('>',18,15,10),'interest_cover':('>',5,3,2),'cash_conversion':('>',.9,.8,.6)},
'Other':{'roce':('>',20,15,10),'debt_equity':('<',.5,.8,1),'cash_conversion':('>',.9,.8,.6)}}
OVERRIDES={'Life insurance':{'vnb_growth':('>',25,15,10)},'General insurance':{'combined_ratio':('<',98,100,105)},'SaaS and software products':{'arr_growth':('>',30,25,20),'nrr':('>',115,110,100),'gross_margin':('>',70,65,55),'runway_months':('>',24,18,12)},'REITs and InvITs':{'distribution_cover':('>',1.2,1.1,1),'dscr':('>',1.5,1.3,1.2)},'Real estate':{'presales_growth':('>',25,15,10)},'Electronics manufacturing':{'incremental_roic':('>',20,15,12)},'Hospitals':{'occupancy':('>',70,60,50)},'Retail':{'same_store_growth':('>',12,8,5)},'Jewellery':{'inventory_turns':('>',4,3,2)},'Telecom':{'arpu_growth':('>',15,10,5)},'Hotels':{'revpar_growth':('>',15,10,5)},'Asset management':{'aum_growth':('>',25,15,10)}}
REPLACE={'SaaS and software products','REITs and InvITs'}
SPECIAL={'Banking','Lending','Insurance','Power','Cyclical','Real assets'}
ALIASES={'Market Capitalization':'market_cap','Sales growth 3Years':'revenue_cagr','Profit growth 3Years':'profit_cagr','EPS growth 3Years':'eps_cagr','Return on capital employed':'roce','Return on equity':'roe','Return on assets':'roa','Debt to equity':'debt_equity','Interest Coverage Ratio':'interest_cover','Price to Earning':'pe','Pledged percentage':'pledge','Price to book value':'pb','EVEBITDA':'ev_ebitda'}
WEIGHTS={'Growth':15,'Financial strength':15,'Earnings quality':15,'Valuation':15,'Moat':15,'Governance':10,'Future growth':10,'Liquidity':5}
ASSESS={'Moat':'moat_score','Governance':'governance_score','Future growth':'future_score','Liquidity':'liquidity_score','Earnings quality':'earnings_quality_score'}
def number(x):
 try:
  n=float(str(x).replace(',','').replace('%','').strip()); return n if math.isfinite(n) else None
 except (ValueError,TypeError): return None

def profile(sector):
 g=SECTORS[sector]; return {**({} if sector in REPLACE else PROFILES[g]),**OVERRIDES.get(sector,{})}
def query(sector,strategy):
 i=['strict','balanced','emerging'].index(strategy); g=SECTORS[sector]; rules=['market_cap >= 1000','market_cap <= 10000']
 if g not in SPECIAL and sector not in REPLACE:
  t=[25,18,15][i]; rules += [f'revenue_cagr > {t}',f'profit_cagr > {t}',f'eps_cagr > {[25,15,10][i]}']
 rules += [f'{k} {op} {vals[i]}' for k,(op,*vals) in profile(sector).items()]
 return ' AND\n'.join(rules)
FIELDS=set(ALIASES.values())|{k for s in SECTORS for k in profile(s)}|{'min_revenue_yoy','min_profit_yoy','min_eps_yoy','cfo_pat','margin_of_safety','fcf','price','fair_value','pat','shares','revenue','ebitda','avg_daily_value','annual_profit_positive','annual_revenue_positive','debt','cash'}|set(ASSESS.values())
def parse(q):
 out=[]
 for part in re.split(r'\s+AND\s+',q.strip(),flags=re.I):
  m=re.fullmatch(r'\s*([A-Za-z][A-Za-z0-9_ ]*?)\s*(>=|<=|!=|=|>|<)\s*(-?\d+(?:\.\d+)?)\s*',part)
  if not m: raise ValueError('Use field comparison number joined by AND; invalid: '+part[:100])
  field,op,v=m.groups(); field=ALIASES.get(field.strip(),field.strip())
  if field not in FIELDS: raise ValueError('Unknown field: '+field)
  if not math.isfinite(float(v)):raise ValueError('Threshold is too large')
  out.append((field,op,float(v)))
 if not out: raise ValueError('Empty query')
 return out

def compare(a,op,b): return {'>':a>b,'<':a<b,'>=':a>=b,'<=':a<=b,'=':a==b,'!=':a!=b}[op]
def enrich(r):
 r=dict(r)
 for alias,k in ALIASES.items():
  if k not in r and alias in r:r[k]=r[alias]
 for name in ['revenue','profit','eps']:
  a=[number(r.get(f'{name}_y{i}')) for i in range(4)]
  for k in (f'{name}_cagr',f'min_{name}_yoy',f'annual_{name}_positive'):
   r.pop(k,None)
  if all(x is not None and x>0 for x in a):
   r[f'{name}_cagr']=((a[3]/a[0])**(1/3)-1)*100;r[f'min_{name}_yoy']=min((a[i]/a[i-1]-1)*100 for i in range(1,4));r[f'annual_{name}_positive']=1
  elif all(x is not None for x in a):r[f'annual_{name}_positive']=0
 r.pop('margin_of_safety',None)
 p,f=number(r.get('price')),number(r.get('fair_value'))
 if p is not None and f is not None and f>0 and p>0:r['margin_of_safety']=(1-p/f)*100
 return r

def evaluate(row,strategy,q=None):
 r=enrich(row);sector=r['sector']; g=SECTORS[sector]; rules=parse(q or query(sector,strategy)); checks=[]
 if strategy=='strict' and g not in SPECIAL and sector not in REPLACE:
  rules += [(k,'>',25) for k in ['min_revenue_yoy','min_profit_yoy','min_eps_yoy','revenue_cagr','profit_cagr']]+[('annual_profit_positive','=',1),('annual_revenue_positive','=',1)]
 # invariant universe; cannot bypass via custom query
 rules += [('market_cap','>=',1000),('market_cap','<=',10000)]
 for field,op,target in dict.fromkeys(rules):
  a=number(r.get(field)); checks.append({'field':field,'op':op,'target':target,'actual':a,'status':'missing' if a is None else 'pass' if compare(a,op,target) else 'fail'})
 flag=str(r.get('risk_gate','')).lower(); blocked=flag in ('reject','blocked','fraud','default'); verified=(r.get('demo')=='yes' or str(r.get('board','')).lower()=='mainboard') and flag=='clear' and bool(r.get('source_url')) and bool(r.get('as_of')) and bool(r.get('fy_end')) and str(r.get('reviewed','')).lower()=='yes'
 def proportion(cs):return sum(c['status']=='pass' for c in cs)/len(cs) if cs and all(c['status']!='missing' for c in cs) else None
 growth=[c for c in checks if any(x in c['field'] for x in ('growth','cagr','yoy','positive'))]; financial=[c for c in checks if c not in growth and c['field']!='market_cap']
 subs={'Growth':proportion(growth),'Financial strength':proportion(financial),'Valuation':None}
 mos=number(r.get('margin_of_safety'))
 if mos is not None:subs['Valuation']=max(0,min(1,mos/30))
 for k,f in ASSESS.items():
  v=number(r.get(f));subs[k]=v/100 if v is not None and 0<=v<=100 else None
 # Some specialist profiles intentionally have no growth rule. Never waive a
 # required category merely because it was removed from a custom expression.
 applicable=100
 if not growth and (g in SPECIAL or sector in REPLACE) and not any('growth' in k or 'cagr' in k for k in profile(sector)):
  applicable-=WEIGHTS['Growth']
 score=round(sum(WEIGHTS[k]*(v or 0) for k,v in subs.items())*100/applicable,1)
 coverage=round(sum(WEIGHTS[k] for k,v in subs.items() if v is not None)*100/applicable,1)
 missing=any(c['status']=='missing' for c in checks); fail=any(c['status']=='fail' for c in checks)
 status='Rejected' if blocked or fail else 'Needs verification' if missing or not verified or coverage<100 else 'High priority' if score>=85 else 'Promising' if score>=75 else 'Watchlist' if score>=65 else 'Low priority'
 return {'stock':r,'applicable':applicable,'score':score,'coverage':coverage,'status':status,'checks':checks,'subscores':{k:None if v is None else round(v*WEIGHTS[k],2) for k,v in subs.items()},'eligible':status in ('High priority','Promising','Watchlist'),'forensics':{} if g in ('Banking','Lending','Insurance') else forensic(r)}

def scenario(pat,shares,price,growth,exit_pe,dilution,years):
 if not all(math.isfinite(x) for x in (pat,shares,price,growth,exit_pe,dilution,years)) or min(pat,shares,price,exit_pe)<=0 or growth<=-100 or dilution<=-100 or years<=0:raise ValueError('Invalid scenario')
 profit=pat*(1+growth/100)**years; eps=profit/(shares*(1+dilution/100)**years); future=eps*exit_pe; multiple=future/price
 result=dict(profit=profit,eps=eps,future_price=future,multiple=multiple,cagr=(multiple**(1/years)-1)*100)
 if not all(math.isfinite(v) for v in result.values()):raise ValueError('Scenario is outside numeric limits')
 return result

def dcf(fcf, growth, wacc, terminal_growth, net_debt, shares, years):
 if not all(math.isfinite(x) for x in [fcf,growth,wacc,terminal_growth,net_debt,shares,years]) or fcf<=0 or shares<=0 or not 1<=years<=30 or int(years)!=years or growth<=-100 or terminal_growth<=-100 or wacc<=max(0,terminal_growth):raise ValueError('DCF requires positive starting FCFF and shares; WACC above terminal growth; 1–30 whole years')
 flows=[fcf*(1+growth/100)**i for i in range(1,int(years)+1)]
 pv=sum(v/(1+wacc/100)**i for i,v in enumerate(flows,1));tv=flows[-1]*(1+terminal_growth/100)/((wacc-terminal_growth)/100)/(1+wacc/100)**years
 ev=pv+tv;eq=ev-net_debt
 return {'enterprise_value':ev,'equity_value':eq,'fair_value_per_share':eq/shares,'terminal_value_share_pct':tv/ev*100}

def forensic(row):
 # All values must be from the same reporting scope and comparable periods.
 out={}
 for name,top,bottom in [('CFO/PAT','cfo','pat'),('Sloan accrual ratio','accruals','average_assets'),('Receivable days','average_receivables','revenue'),('Inventory days','average_inventory','cogs'),('Payable days','average_payables','cogs')]:
  a,b=number(row.get(top)),number(row.get(bottom));out[name]=None if a is None or b is None or b<=0 else a/b*(365 if 'days' in name else 1)
 vals=[out[k] for k in ['Receivable days','Inventory days','Payable days']];out['Cash conversion cycle']=None if any(v is None for v in vals) else vals[0]+vals[1]-vals[2]
 return out
