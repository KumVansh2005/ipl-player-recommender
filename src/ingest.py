"""Cricsheet JSON ingestion; no external dataset is bundled."""
import json, zipfile, urllib.request, sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://cricsheet.org/downloads/ipl_json.zip'
BOWLER_WICKETS = {'bowled','caught','caught and bowled','lbw','stumped','hit wicket'}


def download(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(URL, path)
    return path


def parse_match(m, match_id):
    info = m['info']; season = int(str(info['season']).split('/')[0])
    names = info['registry']['people']; people = {}
    def pid(name):
        key = names[name]; people[key] = name; return key
    match = (str(match_id), season, str(info['dates'][0]), info.get('venue',''), *info['teams'], info.get('outcome',{}).get('winner'))
    deliveries = []; dismissals = []
    for i, innings in enumerate(m['innings'], 1):
        if innings.get('super_over') or i > 2: continue
        for over in innings['overs']:
            for j, d in enumerate(over['deliveries'], 1):
                extras = d.get('extras',{}); r = d['runs']; batter = pid(d['batter']); bowler = pid(d['bowler'])
                # Batter balls exclude wides; no-ball deliveries with no bat runs are excluded.
                faced = int(not extras.get('wides') and (not extras.get('noballs') or r['batter'] > 0))
                legal = int(not (extras.get('wides') or extras.get('noballs')))
                charged = r['batter'] + extras.get('wides',0) + extras.get('noballs',0)
                wickets = sum(w['kind'] in BOWLER_WICKETS for w in d.get('wickets',[]))
                delivery_id = f'{match_id}:{i}:{over["over"]}:{j}'
                deliveries.append((delivery_id,str(match_id),i,over['over']+1,innings['team'],batter,bowler,r['batter'],r['total'],faced,legal,charged,wickets,int(r['batter'] in (4,6) and not r.get('non_boundary',False))))
                for k,w in enumerate(d.get('wickets',[])):
                    if w['kind'] not in ('retired hurt','retired not out'):
                        dismissals.append((f'{delivery_id}:{k}', delivery_id,pid(w['player_out']),w['kind']))
    return match, people, deliveries, dismissals


def import_matches(records, db, start=2018, end=2025):
    db = Path(db); db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db) as con:
        con.execute('PRAGMA foreign_keys=ON')
        con.executescript((ROOT/'sql/schema.sql').read_text())
        for match_id,m in records:
            season = int(str(m['info']['season']).split('/')[0])
            if not start <= season <= end: continue
            match, people, balls, outs = parse_match(m,match_id)
            con.executemany('INSERT OR IGNORE INTO players VALUES (?,?)',people.items())
            con.execute('INSERT INTO matches VALUES (?,?,?,?,?,?,?)',match)
            con.executemany('INSERT INTO deliveries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',balls)
            con.executemany('INSERT INTO dismissals VALUES (?,?,?,?)',outs)
        counts = {t:con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ['players','matches','deliveries','dismissals']}
        if not counts['deliveries']: raise ValueError('No deliveries found for requested seasons.')
        return counts


def zip_records(path):
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            if name.endswith('.json'):
                yield Path(name).stem,json.loads(z.read(name))
