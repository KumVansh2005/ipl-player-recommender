"""Rank candidates within each role, then apply optional budget filters."""
import pandas as pd

ROLES=['Batter','Powerplay batter','Finisher','Bowler','Death bowler','All-rounder']


def rank_players(forecast,role,prices=None,budget=None,weight_value=0.0):
    d=forecast.copy(); bat=d.pred_runs_per_innings.notna(); bowl=d.pred_wickets_per_innings.notna()
    if role=='Batter': mask=bat; weights={'pred_runs_per_innings':(.6,True),'pred_strike_rate':(.4,True)}
    elif role=='Powerplay batter': mask=bat&(d.pp_balls>=36); weights={'pred_runs_per_innings':(.3,True),'pred_strike_rate':(.3,True),'pp_sr':(.4,True)}
    elif role=='Finisher': mask=bat&(d.death_balls>=24); weights={'pred_strike_rate':(.4,True),'death_sr':(.6,True)}
    elif role=='Bowler': mask=bowl; weights={'pred_wickets_per_innings':(.6,True),'pred_economy':(.4,False)}
    elif role=='Death bowler': mask=bowl&(d.death_legal>=24); weights={'pred_wickets_per_innings':(.3,True),'pred_economy':(.2,False),'death_economy':(.5,False)}
    elif role=='All-rounder': mask=bat&bowl; weights={'pred_runs_per_innings':(.3,True),'pred_strike_rate':(.2,True),'pred_wickets_per_innings':(.3,True),'pred_economy':(.2,False)}
    else: raise ValueError('Unknown role')
    d=d.loc[mask].dropna(subset=list(weights)).copy(); d['impact_score']=0.0
    for col,(w,higher) in weights.items():
        d['impact_score']+=100*w*d[col].rank(pct=True,ascending=higher)
    d['price_cr']=float('nan')
    if prices is not None:
        p=prices.copy(); p['player_id']=p.player_id.astype(str); p['price_cr']=pd.to_numeric(p.price_cr,errors='raise')
        if p.player_id.duplicated().any() or p.price_cr.isna().any() or (p.price_cr<=0).any(): raise ValueError('Prices must be unique by player ID, numeric and positive.')
        d=d.drop(columns='price_cr').merge(p[['player_id','price_cr']],on='player_id',how='left',validate='one_to_one')
    d['value_per_cr']=d.impact_score/d.price_cr; d['recommendation_score']=d.impact_score
    if weight_value:
        if not 0<=weight_value<=1: raise ValueError('Value weight must be in [0,1].')
        d=d.dropna(subset=['price_cr']); d['recommendation_score']=(1-weight_value)*d.impact_score+weight_value*100*d.value_per_cr.rank(pct=True)
    if budget is not None: d=d[d.price_cr.le(budget)]
    return d.sort_values(['recommendation_score','player_id'],ascending=[False,True]).reset_index(drop=True)
