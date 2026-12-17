"""Deterministic synthetic cricket-like data for smoke tests, NOT real IPL results."""
import random
from itertools import combinations


def demo_records(start=2018,end=2025):
    rng=random.Random(42)
    teams={f'Demo Team {t}':[f'Demo {t}{i:02}' for i in range(1,12)] for t in 'ABCD'}
    skills={p:rng.uniform(.75,1.4) for roster in teams.values() for p in roster}
    registry={p:p.replace(' ','_') for p in skills}
    for year in range(start,end+1):
        for n,(a,b) in enumerate(list(combinations(teams,2))*2):
            innings=[]
            for batting,bowling in [(a,b),(b,a)]:
                roster=teams[batting]; bowlers=teams[bowling][5:]; striker,non=roster[:2]; next_bat=2; overs=[]; all_out=False
                for o in range(20):
                    ds=[]; bowler=bowlers[o%len(bowlers)]
                    for _ in range(6):
                        wicket=rng.random()<.035*skills[bowler]; r=0 if wicket else rng.choices([0,1,2,3,4,6],[32,32,10,2,14*skills[striker],7*skills[striker]])[0]
                        d={'batter':striker,'bowler':bowler,'non_striker':non,'runs':{'batter':r,'extras':0,'total':r}}
                        if wicket:
                            d['wickets']=[{'kind':'bowled','player_out':striker}]
                            if next_bat==11: all_out=True
                            else: striker=roster[next_bat]; next_bat+=1
                        elif r%2: striker,non=non,striker
                        ds.append(d)
                        if all_out: break
                    overs.append({'over':o,'deliveries':ds}); striker,non=non,striker
                    if all_out: break
                innings.append({'team':batting,'overs':overs})
            totals=[sum(d['runs']['total'] for o in i['overs'] for d in o['deliveries']) for i in innings]
            outcome={'winner':[a,b][totals[1]>totals[0]]} if totals[0]!=totals[1] else {'result':'tie'}
            yield f'demo-{year}-{n}',{'info':{'season':year,'dates':[f'{year}-04-{n+1:02}'],'teams':[a,b],'venue':'Demo Stadium','registry':{'people':registry},'outcome':outcome},'innings':innings}
