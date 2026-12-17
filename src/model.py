"""Chronological, role-specific regression with a last-season baseline."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error

FEATURES=['bat_innings','runs','balls','boundaries','pp_balls','death_balls','run_sd','runs_per_innings','strike_rate','pp_sr','death_sr','bowl_innings','legal_balls','wickets','wickets_per_innings','economy','death_legal','death_economy','death_wickets']
TARGETS={'runs_per_innings':('bat_innings','balls',3,60),'strike_rate':('bat_innings','balls',3,60),'wickets_per_innings':('bowl_innings','legal_balls',3,60),'economy':('bowl_innings','legal_balls',3,60)}


def divide(a,b): return a/b.replace(0,np.nan)


def enrich(s):
    s=s.copy(); s['run_sd']=np.sqrt(s.run_variance.clip(lower=0)); s['runs_per_innings']=divide(s.runs,s.bat_innings); s['strike_rate']=100*divide(s.runs,s.balls); s['pp_sr']=100*divide(s.pp_runs,s.pp_balls); s['death_sr']=100*divide(s.death_runs,s.death_balls); s['wickets_per_innings']=divide(s.wickets,s.bowl_innings); s['economy']=6*divide(s.conceded,s.legal_balls); s['death_economy']=6*divide(s.death_conceded,s.death_legal); s['batting_average']=divide(s.runs,s.dismissals)
    return s


def eligible(s,target):
    innings,balls,mi,mb=TARGETS[target]; return (s[innings]>=mi)&(s[balls]>=mb)


def train_predict(s):
    s=enrich(s); latest=int(s.season.max()); current=s[s.season==latest].copy()
    if s.season.nunique()<4: raise ValueError('Use at least four seasons for chronological evaluation.')
    metrics=[]; importance=[]
    for target,(innings,balls,mi,mb) in TARGETS.items():
        subset=s[eligible(s,target)].copy()
        nxt=subset[['player_id','season',target]].rename(columns={target:'y'}); nxt['season']-=1
        pairs=subset.merge(nxt,on=['player_id','season'],validate='one_to_one').dropna(subset=['y']); pairs['target_year']=pairs.season+1
        train=pairs[pairs.target_year<latest]; test=pairs[pairs.target_year==latest]
        if len(train)<10 or len(test)<2: raise ValueError(f'Insufficient chronological samples for {target}; add seasons.')
        def make(): return make_pipeline(SimpleImputer(strategy='median',add_indicator=True),RandomForestRegressor(n_estimators=120,max_depth=7,min_samples_leaf=3,random_state=42,n_jobs=2))
        model=make().fit(train[FEATURES],train.y); pred=model.predict(test[FEATURES]); baseline=test[target]
        metrics.append(dict(target=target,holdout_season=latest,train_rows=len(train),test_rows=len(test),mae=mean_absolute_error(test.y,pred),rmse=np.sqrt(mean_squared_error(test.y,pred)),baseline_mae=mean_absolute_error(test.y,baseline)))
        model=make().fit(pairs[FEATURES],pairs.y); mask=eligible(current,target)
        current['pred_'+target]=np.nan
        if mask.any(): current.loc[mask,'pred_'+target]=model.predict(current.loc[mask,FEATURES])
        names=model[0].get_feature_names_out(FEATURES)
        importance.extend(dict(target=target,feature=n,importance=float(v)) for n,v in zip(names,model[1].feature_importances_))
    current['forecast_season']=latest+1
    return s,current,pd.DataFrame(metrics),pd.DataFrame(importance)
