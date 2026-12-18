import pytest
from fastapi.testclient import TestClient
import app

@pytest.fixture
def client(tmp_path,monkeypatch):
 monkeypatch.setattr(app,'DB',tmp_path/'test.db')
 return TestClient(app.app)
def test_empty_and_demo(client):
 assert client.get('/').status_code==200
 assert client.get('/api/rank').json()['count']==0
 d=client.get('/api/rank?demo=true').json();assert d['count']>100;assert len(d['eligible'])<=100
 assert all(r['stock']['demo']=='yes' for r in d['eligible'])
def test_query_persistence(client):
 p={'sector':'Defence and aerospace','strategy':'balanced','query':'market_cap > 2000'}
 assert client.post('/api/query',json=p).status_code==200
 assert client.get('/api/query',params={k:p[k] for k in ('sector','strategy')}).json()['query']==p['query']
 p['query']='garbage';assert client.post('/api/query',json=p).status_code==400
def test_import_rejects_demo(client):
 assert client.post('/api/import',content='isin,name,sector,demo\nINE000A01001,Example,Defence and aerospace,yes\n').status_code==400

CSV = 'isin,name,sector\nINE000A01001,Fixture,IT services\n'

def test_import_preview_search_watch(client):
    assert client.post('/api/import?preview=true', content=CSV).json()['replacements']==0
    assert client.get('/api/rank').json()['count']==0
    assert client.post('/api/import', content=CSV).json()['imported']==1
    assert client.post('/api/import?preview=true', content=CSV).json()['replacements']==1
    assert client.get('/api/rank?search=fix').json()['count']==1
    assert client.get('/api/rank?search=other').json()['count']==0
    stock={'isin':'INE000A01001'}
    assert client.post('/api/watch',json=stock).json()['saved']
    assert client.get('/api/rank?saved=true').json()['count']==1
    assert client.get('/api/rank?saved=true&demo=true').json()['count']==0
    assert not client.post('/api/watch',json=stock).json()['saved']

@pytest.mark.parametrize('bad',[
    'INE000A01001,Duplicate,IT services',
    'INE000A01002,Invalid,Unknown',
    'INE000A01002,Missing',
    'INE000A01002,Extra,IT services,extra',
])
def test_atomic_import(client,bad):
    assert client.post('/api/import', content=CSV+bad).status_code==400
    assert client.get('/api/rank').json()['count']==0

def test_provider(client,monkeypatch):
    path='/api/quote/INE000A01001'
    monkeypatch.delenv('UPSTOX_ACCESS_TOKEN',raising=False)
    assert client.get(path).status_code==503
    monkeypatch.setenv('UPSTOX_ACCESS_TOKEN','test-token')
    from unittest.mock import Mock
    response=Mock(status_code=200)
    response.json.return_value={'data':{'NSE_EQ:TEST':{'instrument_token':'NSE_EQ|INE000A01001','last_price':128,'cp':120}}}
    get=Mock(return_value=response)
    monkeypatch.setattr(app.requests,'get',get)
    result=client.get(path)
    assert result.json()['price']==128 and 'test-token' not in result.text
    assert get.call_args.kwargs['params']=={'instrument_key':'NSE_EQ|INE000A01001'}
    assert client.get('/api/quote/INE000A01002').status_code==502
    response.status_code=401
    assert client.get(path).status_code==502
    assert client.get('/api/rank').json()['count']==0
