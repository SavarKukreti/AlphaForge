import json
from unittest.mock import Mock
import pytest
from fastapi import HTTPException
import analyst

def market_data():
    return dict(day='2026-12-17',rows=[
        dict(symbol=f'ITEM{i}',industry='Power',close=i,volume=i*10,change=i-20)
        for i in range(1,51)])

def test_selection(tmp_path,monkeypatch):
    db=tmp_path/'local.db'
    market=market_data()
    payload=dict(day=market['day'],symbols=[r['symbol'] for r in market['rows']],question='Find the biggest winners')
    screen=analyst.save_screen(db,market,payload)
    assert analyst.read_screen(db)==screen
    assert analyst.summarize(screen['rows'])['advances']==30
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    with pytest.raises(HTTPException):
        analyst.analyze(screen)
    for invalid in [dict(day='2020-01-01'),dict(symbols=['INVALID']),dict(symbols=[])]:
        with pytest.raises(HTTPException):
            analyst.save_screen(db,market,{**payload,**invalid})
    assert analyst.read_screen(db)==screen

def test_screen_ai(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','test')
    def response(text):
        result=Mock(status_code=200)
        result.json.return_value={'status':'completed','output':[{'content':[{'type':'output_text','text':text}]}]}
        return result
    plan=dict(sort='change',rules=[dict(field='close',op='>',value=10)])
    post=Mock(side_effect=[response(json.dumps(plan)),response('Example result')])
    monkeypatch.setattr(analyst.requests,'post',post)
    result=analyst.analyze(dict(**market_data(),question='Find gainers above 10'))
    assert len(result['symbols'])==40
    assert result['symbols'][0]=='ITEM50'
    assert result['answer']=='Example result'
    assert len(json.loads(post.call_args.kwargs['json']['input'])['first_rows'])==30
    assert post.call_args.kwargs['json']['store'] is False
    with pytest.raises(ValueError):
        analyst.filter_plan([],dict(rules=[dict(field='fake',op='>',value=0)]))

def test_local_endpoint(tmp_path,monkeypatch):
    import app
    from fastapi.testclient import TestClient
    monkeypatch.setattr(app,'DB',tmp_path/'api.db')
    feed=Mock()
    feed.read.return_value=market_data()
    monkeypatch.setattr(app.app.state,'market',feed,raising=False)
    client=TestClient(app.app)
    data={'day':'2026-12-17','symbols':['ITEM1','ITEM2']}
    assert client.post('/api/analysis',json=data,headers={'Origin':'https://other.invalid'}).status_code==403
    assert client.post('/api/analysis',json=data).json()['summary']['count']==2
    assert len(analyst.read_screen(app.DB)['rows'])==2
