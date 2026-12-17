import argparse,sqlite3,json
from pathlib import Path
import pandas as pd
from src.ingest import ROOT,download,zip_records,import_matches
from src.demo import demo_records
from src.model import train_predict
from src.recommend import rank_players,ROLES


def main():
    p=argparse.ArgumentParser(); p.add_argument('--demo',action='store_true'); p.add_argument('--zip',type=Path,default=ROOT/'data/ipl_json.zip'); p.add_argument('--start',type=int,default=2018); p.add_argument('--end',type=int,default=2025); p.add_argument('--output',type=Path,default=ROOT/'outputs'); args=p.parse_args()
    out=args.output; out.mkdir(parents=True,exist_ok=True)
    if args.demo: records=demo_records(args.start,args.end)
    else:
        if not args.zip.exists(): download(args.zip)
        records=zip_records(args.zip)
    db=out/'ipl.sqlite'; counts=import_matches(records,db,args.start,args.end)
    with sqlite3.connect(db) as con: raw=pd.read_sql_query((ROOT/'sql/player_season.sql').read_text(),con)
    stats,forecast,metrics,importance=train_predict(raw)
    for name,frame in [('player_season',stats),('forecast',forecast),('metrics',metrics),('feature_importance',importance)]: frame.to_csv(out/f'{name}.csv',index=False)
    ranks=pd.concat([rank_players(forecast,r).assign(role=r) for r in ROLES],ignore_index=True); ranks.to_csv(out/'recommendations.csv',index=False)
    if args.demo: forecast[['player_id','player_name']].assign(price_cr=[round(0.5+(i%15)*.65,2) for i in range(len(forecast))]).to_csv(out/'demo_prices.csv',index=False)
    (out/'metadata.json').write_text(json.dumps({'mode':'SYNTHETIC DEMO' if args.demo else 'Cricsheet historical data','first_season':int(stats.season.min()),'last_season':int(stats.season.max()),'counts':counts},indent=2))
    print(counts); print(metrics.to_string(index=False)); print(f'Outputs: {out}')

if __name__=='__main__': main()
