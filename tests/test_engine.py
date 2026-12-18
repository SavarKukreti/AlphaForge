import pytest
from engine import evaluate,scenario,parse,query,SECTORS,enrich
from app import demo_rows

def test_queries():
 for s in SECTORS:
  for t in ['strict','balanced','emerging']:assert parse(query(s,t))
def test_strict_annual():
 r=next(demo_rows());r.update(revenue_y0=100,revenue_y1=130,revenue_y2=143,revenue_y3=220)
 assert enrich(r)['revenue_cagr']>25
 assert not evaluate(r,'strict')['eligible']
def test_governance():
 r=next(demo_rows());r['risk_gate']='reject';assert not evaluate(r,'balanced')['eligible']
def test_missing():
 r=next(demo_rows());r.pop('roce');assert not evaluate(r,'strict')['eligible']
def test_marketcap():
 r=next(demo_rows());r['market_cap']=500;assert not evaluate(r,'balanced','market_cap > 0')['eligible']
def test_scenario():
 assert scenario(100,10,100,0,10,0,5)['multiple']==1
 assert scenario(100,10,100,25,10,0,5)['multiple']==pytest.approx(1.25**5)
def test_unknown():
 with pytest.raises(ValueError):parse('made_up_field > 1')
def test_imported_mainboard():
 r=next(demo_rows());r['demo']='no';assert not evaluate(r,'balanced')['eligible']

def test_dcf():
 from engine import dcf
 assert dcf(100,0,10,0,0,10,5)['fair_value_per_share']==pytest.approx(100)
 with pytest.raises(ValueError):dcf(100,0,5,5,0,10,5)
def test_forensic():
 from engine import forensic
 d=forensic(dict(cfo=80,pat=100,revenue=365,average_receivables=30,cogs=365,average_inventory=20,average_payables=10))
 assert d['CFO/PAT']==.8 and d['Cash conversion cycle']==40

def test_specialist_coverage():
    for row in demo_rows():
        if row['isin'].endswith('0'):
            result=evaluate(row,'strict')
            assert result['eligible'],row['sector']
            assert result['coverage']==100
            assert result['score']<=100

def test_missing_price():
    row=next(demo_rows())
    row.pop('price')
    row['margin_of_safety']=99
    assert not evaluate(row,'strict')['eligible']
