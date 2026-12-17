"""IPL Recruitment Lab — run with python -m streamlit run app.py."""
from pathlib import Path
import json
import sqlite3
import pandas as pd
import streamlit as st
from src.recommend import ROLES, rank_players

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='IPL Recruitment Lab', page_icon='🏏', layout='wide')
st.title('🏏 IPL Recruitment Lab')
st.caption('Player intelligence • SQL analytics • Machine learning')
folder = Path(st.sidebar.text_input('Pipeline output folder', str(ROOT/'outputs'))).expanduser()
required = ['metadata.json', 'forecast.csv', 'player_season.csv', 'metrics.csv', 'feature_importance.csv']
if not all((folder / name).is_file() for name in required):
    st.info('Generate the project outputs first, then refresh this page.')
    st.code('python pipeline.py --demo\npython -m streamlit run app.py', language='bash')
    st.stop()
meta = json.loads((folder/'metadata.json').read_text())
demo = meta['mode'] == 'SYNTHETIC DEMO'
if demo:
    st.warning('SYNTHETIC DEMO — fictional players, match records and prices. Do not report these as IPL findings.')
else:
    st.info('Cricsheet historical data. Forecasts are retrospective if the target season has already occurred. Prices and availability are not predicted.')

@st.cache_data
def read_csv(path, modified):
    return pd.read_csv(path, dtype={'player_id': str})

def load(name):
    path = folder / f'{name}.csv'
    return read_csv(str(path), path.stat().st_mtime_ns)

forecast = load('forecast')
history = load('player_season')
metrics = load('metrics')
importance = load('feature_importance')
counts = meta['counts']
cols = st.columns(4)
for col, label, val in zip(cols, ['Matches', 'Deliveries', 'Players', 'Forecast season'],
                           [counts['matches'], counts['deliveries'], counts['players'], int(forecast.forecast_season.iloc[0])]):
    col.metric(label, f'{val:,}')
st.sidebar.caption(f"History: {meta['first_season']}–{meta['last_season']}")
st.sidebar.markdown('**Workflow**\n\nJSON → Python → SQL → Features → Random Forest → Ranking')

recruit, analytics, sql_tab, model_tab = st.tabs(['Player recommendations', 'Historical analytics', 'SQL explorer', 'Model evaluation'])

with recruit:
    st.subheader('Find the right player for your franchise')
    left, right = st.columns([2, 1])
    role = left.selectbox('Required role', ROLES)
    limit = right.slider('Shortlist size', 3, 30, 10)
    prices, budget, weight = None, None, 0.0
    upload = st.file_uploader('Optional price CSV (player_id, price_cr)', type='csv')
    st.download_button('Download price template', forecast[['player_id','player_name']].assign(price_cr='').to_csv(index=False), 'price_template.csv', 'text/csv')
    use_demo = demo and (folder/'demo_prices.csv').is_file() and st.checkbox('Use fictional demo prices', value=True)
    try:
        if upload is not None:
            prices = pd.read_csv(upload, dtype={'player_id': str})
        elif use_demo:
            prices = load('demo_prices')
        if prices is not None:
            b, w = st.columns(2)
            budget = b.number_input('Maximum price per player (₹ crore)', min_value=0.1, value=10.0, step=0.5)
            weight = w.slider('Value-for-money weight', 0.0, 1.0, 0.25, 0.05)
        eligible = rank_players(forecast, role, prices, budget, weight)
        ranked = eligible.head(limit).copy()
        if ranked.empty:
            st.warning('No eligible players match the current filters. Try another role or increase the budget.')
        else:
            a, b, c = st.columns(3)
            a.metric('Eligible candidates', len(eligible))
            b.metric('Top-ranked player', ranked.player_name.iloc[0])
            c.metric('Top recommendation score', f'{ranked.recommendation_score.iloc[0]:.1f}/100')
            ranked.insert(0, 'rank', range(1, len(ranked)+1))
            display = ['rank','player_name','impact_score','recommendation_score','price_cr','pred_runs_per_innings','pred_strike_rate','pred_wickets_per_innings','pred_economy','death_sr','death_economy']
            st.dataframe(ranked[display].round(2), hide_index=True, use_container_width=True)
            st.bar_chart(ranked.assign(label=ranked.player_name+' ('+ranked.player_id+')').set_index('label')[['recommendation_score','impact_score']])
            if prices is not None:
                st.scatter_chart(ranked, x='price_cr', y='impact_score')
            st.download_button('Download shortlist CSV', ranked.to_csv(index=False), 'shortlist.csv', 'text/csv')
    except (ValueError, KeyError, pd.errors.ParserError, UnicodeError) as exc:
        st.error(f'Check the price file: {exc}')
    st.caption('Role-specific percentile scores are relative ranks, not probabilities. Price inputs are assumptions or historical values, not predicted auction prices. Budget is per player.')

with analytics:
    st.subheader('Player performance over time')
    lookup = history[['player_id','player_name']].drop_duplicates('player_id').sort_values('player_name')
    labels = dict(zip(lookup.player_id, lookup.player_name))
    player = st.selectbox('Select player', lookup.player_id.tolist(), format_func=lambda x: f'{labels[x]} ({x})')
    h = history[history.player_id == player].sort_values('season')
    a,b = st.columns(2)
    a.markdown('**Runs by season**'); a.line_chart(h.set_index('season')[['runs']])
    b.markdown('**Wickets by season**'); b.line_chart(h.set_index('season')[['wickets']])
    a.markdown('**Batting strike rate by phase**'); a.line_chart(h.set_index('season')[['strike_rate','pp_sr','death_sr']])
    b.markdown('**Bowling economy**'); b.line_chart(h.set_index('season')[['economy','death_economy']])
    st.dataframe(h[['season','runs','strike_rate','wickets','economy','run_sd']].round(2), hide_index=True, use_container_width=True)
    st.markdown('**Predicted batting performance — eligible batters**')
    st.scatter_chart(forecast.dropna(subset=['pred_runs_per_innings','pred_strike_rate']), x='pred_runs_per_innings', y='pred_strike_rate')

with sql_tab:
    st.subheader('Explore the SQL behind the analytics')
    st.caption('These predefined read-only queries run against the generated SQLite database. The same analytics SQL works with MySQL 8; use the included notebook to connect to MySQL.')
    path = folder/'ipl.sqlite'
    if not path.is_file():
        st.info('The SQL database is missing. Run pipeline.py to generate it.')
    else:
        queries = [q.strip() for q in (ROOT/'sql/analysis_queries.sql').read_text().split(';') if q.strip()]
        names = ['Match coverage by season','Top batters','Death-over economy','Powerplay strike rate','Season ranking (DENSE_RANK)','Year-on-year growth (LAG)','Phase breakdown','Batter vs bowler','Above-average innings','Boundary contribution']
        idx = st.selectbox('Business question', range(len(names)), format_func=lambda i:names[i])
        query = queries[idx]
        st.code(query, language='sql')
        try:
            with sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True) as conn:
                result = pd.read_sql_query(query, conn)
            st.dataframe(result, hide_index=True, use_container_width=True)
            st.download_button('Download SQL results',result.to_csv(index=False),'sql_results.csv','text/csv')
            if idx == 0:
                st.bar_chart(result.set_index('season')['matches'])
        except (sqlite3.Error, pd.errors.DatabaseError) as exc:
            st.error(f'Unable to run query: {exc}')

with model_tab:
    st.subheader('Random Forest vs previous-season baseline')
    st.caption('Chronological holdout on the final observed season. Lower MAE/RMSE is better; compare errors only within the same target.')
    evaluation = metrics.assign(baseline_beaten=metrics.mae < metrics.baseline_mae)
    st.metric('Targets beating baseline', f'{evaluation.baseline_beaten.sum()}/{len(evaluation)}')
    st.dataframe(evaluation.round(3), hide_index=True, use_container_width=True)
    target = st.selectbox('Prediction target', metrics.target.tolist())
    row = metrics[metrics.target==target].iloc[0]
    a,b,c = st.columns(3)
    a.metric('Random Forest MAE',f'{row.mae:.3f}')
    b.metric('Baseline MAE',f'{row.baseline_mae:.3f}')
    c.metric('Random Forest RMSE',f'{row.rmse:.3f}')
    st.bar_chart(pd.DataFrame({'MAE':[row.mae,row.baseline_mae]}, index=['Random Forest','Previous season']))
    st.markdown('**Top model features (refitted model)**')
    st.bar_chart(importance[importance.target==target].nlargest(10,'importance').set_index('feature').importance)
    st.caption('Feature importance is not causation. Predictions assume adequate future participation; injuries, retention, and availability are not modeled.')
