import sqlite3
import pandas as pd
import pytest
from src.ingest import parse_match,import_matches,ROOT
from src.demo import demo_records
from src.model import train_predict
from src.recommend import rank_players


def test_extras_and_runout():
    d={'batter':'A','bowler':'B','runs':{'batter':0,'total':1,'extras':1},'extras':{'wides':1},'wickets':[{'kind':'run out','player_out':'C'}]}
    m={'info':{'season':'2024','dates':['2024-04-01'],'teams':['X','Y'],'registry':{'people':{'A':'a','B':'b','C':'c'}}},'innings':[{'team':'X','overs':[{'over':0,'deliveries':[d]}]}]}
    _,people,balls,outs=parse_match(m,'1'); assert balls[0][9:13]==(0,0,1,0); assert outs[0][2]=='c'; assert people['c']=='C'


def test_demo_pipeline(tmp_path):
    db=tmp_path/'test.sqlite'; counts=import_matches(demo_records(),db); assert counts['matches']==96
    with sqlite3.connect(db) as c:
        data=pd.read_sql_query((ROOT/'sql/player_season.sql').read_text(),c)
        for q in (ROOT/'sql/analysis_queries.sql').read_text().split(';'):
            if q.strip(): c.execute(q).fetchall()
    s,f,m,i=train_predict(data); assert len(m)==4 and (m.holdout_season==2025).all(); assert (f.forecast_season==2026).all(); assert len(i)>0
    ranks=rank_players(f,'Bowler'); assert ranks.recommendation_score.is_monotonic_decreasing
    prices=ranks[['player_id']].assign(price_cr=2.0); assert rank_players(f,'Bowler',prices,1).empty
    assert not rank_players(f,'Bowler',prices,2,.5).empty
    with pytest.raises(ValueError): rank_players(f,'Bowler',pd.concat([prices,prices]),2)
