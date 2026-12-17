# IPL Recruitment Lab

A medium-level end-to-end Data Analyst portfolio project: ball-by-ball SQL analytics, next-season performance forecasting, and budget-aware player shortlisting. The project is designed for recruitment decision support, not automatic team selection or betting.

## Quick start (Windows PowerShell / VS Code)

Install Python 3.10–3.12 and Git. Open this folder in VS Code, then open its terminal.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python pipeline.py --demo
python -m streamlit run app.py
```

If PowerShell blocks activation, use `.venv\Scripts\python.exe` instead of `python` in each command after creating the environment. No administrator changes are required. On macOS/Linux use `source .venv/bin/activate`.

This updated ZIP includes generated synthetic demo outputs, so you may launch Streamlit immediately after installing requirements. Running the demo pipeline again regenerates them. The demo is entirely fictional, deterministic cricket-like data. It validates the workflow, not actual IPL predictive performance. The demo is not a resume finding about real cricket.

## Real IPL data

Stop Streamlit with Ctrl+C. Run:

```bash
python pipeline.py
python -m streamlit run app.py
```

The pipeline downloads the official Cricsheet IPL JSON archive if missing. If automatic download fails, download [the IPL JSON ZIP](https://cricsheet.org/downloads/ipl_json.zip) in your browser and save it as `data/ipl_json.zip` (do not unzip). Then run `python pipeline.py`. You can also supply `--zip /path/to/archive.zip`. The default training window is 2018–2025, forecasting 2026 retrospectively; this is not a live auction forecast. To use a later completed season, change `--end` only after verifying dataset coverage. Use at least four seasons and adequate players. Each run rebuilds the generated database and CSVs. Use `--output outputs_real` and set the dashboard output directory to that path if you want to retain a separate demo run. Generated files and raw data are excluded from Git by default (for custom output paths, add them to `.gitignore`).

Sources: [Cricsheet downloads](https://cricsheet.org/downloads/), [JSON specification](https://cricsheet.org/format/json/), [match data licensing](https://cricsheet.org/matches/). Match data attribution: Cricsheet. Follow the license shipped in the source archive. No external raw match data or third-party auction data is bundled.

### Prices and budget

In Recruitment, download the player ID template. Fill `price_cr` with positive INR crore amounts (1 crore = 100 lakh), using an independently verified price list or explicitly labeled scenario assumptions; remove rows without known prices. Upload the CSV. IDs must be unique. Historical auction prices are not estimates of future clearing prices. A shortlist without prices is valid; unknown prices are excluded when filtering on budget. Demo mode has a fictional price file available via checkbox. The budget is per player, not total team budget. Availability, retained players, overseas limits and actual auction eligibility must be checked separately.

## Architecture

```mermaid
flowchart TD
 A[Cricsheet JSON ZIP or synthetic demo] --> B[Python parser and validation]
 B --> C[(SQLite or optional MySQL export)]
 C --> D[SQL CTEs: player-season features]
 D --> E[Pandas feature engineering]
 E --> F[Chronological ML training and holdout evaluation]
 F --> G[Role-specific percentile ranking]
 G --> H[Streamlit shortlist and CSV export]
```

Four relational tables: players (stable Cricsheet IDs), matches, deliveries, dismissals. Delivery rows link batters and bowlers to players; dismissals are separate to retain run-outs and other wicket details without duplicating deliveries. SQL aggregates batting and bowling separately to avoid fan-out. `sql/analysis_queries.sql` contains ten independent analytics queries covering JOIN, CASE, GROUP BY, HAVING, CTE, DENSE_RANK, LAG and subqueries.

## MySQL 8 (optional but useful for interviews)

The default pipeline uses SQLite so it runs without a database server. To practice MySQL, install MySQL Server 8 and Workbench. In Workbench run:

```sql
CREATE DATABASE IF NOT EXISTS ipl_recruitment;
USE ipl_recruitment;
```

After running the Python pipeline, copy the SQLite tables to the dedicated MySQL database:

```bash
python mysql_export.py --user root --database ipl_recruitment --replace
```

Enter your own MySQL password when prompted. The `--replace` option rebuilds the four project tables, so only use an empty/dedicated project database. Open `sql/player_season.sql` and `sql/analysis_queries.sql` in Workbench and execute each query. The app consumes the CSV outputs from the SQLite pipeline; its new SQL Explorer runs the ten predefined queries directly against SQLite in read-only mode. MySQL is an additional SQL analysis workflow, not the app backend. The MySQL loader and dashboard were not executed in the build environment.

### Connect Jupyter Notebook to SQL

In the project terminal, run `python -m notebook`, open `notebooks/01_sql_python_ml.ipynb`, and run the cells from top to bottom. It defaults to SQLite; to use MySQL, first complete the export above, then change `BACKEND` to `mysql` in the connection cell. Enter the password interactively. The notebook uses SQLAlchemy with `mysql+mysqlconnector`, executes SQL using `pd.read_sql_query`, then feeds the player-season aggregation into the same feature engineering, Random Forest and recommendation functions as the CLI. No credentials are stored in the file. The notebook is read-only with respect to the database and does not rewrite dashboard CSVs. The SQLite notebook path was executed successfully; the MySQL connection needs local verification.

### Dashboard tabs

1. Player recommendations: role, shortlist length, optional price file, budget and value weighting, ranking charts and CSV download.
2. Historical analytics: ID-based player selection, season trends, phase strike rates and economy.
3. SQL explorer: inspect and execute all ten fixed analytics queries, and download results.
4. Model evaluation: target-specific MAE/RMSE, baseline comparison and feature importance.

The Streamlit UI was syntax-checked, but the Streamlit package could not be installed in the build environment. Run it locally to verify rendering.

## Metrics and modeling

* Batting strike rate = 100 × batter runs / balls faced. This implementation excludes wides and no-balls without bat runs from balls faced; check against your preferred scorecard convention.
* Bowling economy = 6 × runs charged to bowler / legal balls. Byes and leg-byes are not charged. Wides and no-balls are illegal balls. Run-outs do not count as bowler wickets.
* Batting average = runs / dismissals, distinct from runs per innings. Run standard deviation measures spread, not necessarily skill.
* Phases use overs 1–6, 7–15 and 16–20, with super overs excluded. Rain-shortened powerplays may differ; phase labels are fixed over bands, not official powerplay metadata.
* Four Random Forest regressors predict next-season runs per batting innings, batting strike rate, wickets per bowling innings and economy. Each task requires at least 3 relevant innings and 60 balls in the source season. Training labels additionally require that threshold in the target season; forecasts are conditional on adequate participation, not predictions of selection or injuries.
* Feature rows from season Y are joined to target values from exactly Y+1. Train on target seasons before the last observed season; evaluate on that last season. Compare MAE and RMSE to a previous-season baseline (baseline MAE). The final model is refit on all available historical pairs, then forecasts from the last observed season. No test-season targets enter the holdout model. Report if the baseline wins. No hyperparameter tuning on the holdout.
* Role scores are weighted within-role metric percentiles: batter 60% predicted runs/innings + 40% predicted SR; bowler 60% predicted wickets/innings + 40% inverse predicted economy; finisher 40% predicted SR + 60% historical death SR; other weights are in `src/recommend.py`. Phase-based roles are inferred from exposure, not official playing positions. Scores are relative ranks, not probabilities or objective market values.
* Value score = impact / input price in crore. Optional blend = (1 − value weight) × impact + value weight × percentile rank of value. Ranking is relative to the role cohort; budget then filters eligible candidates. No collaborative filtering or squad optimization is claimed.

## Files and outputs

```
app.py                    Streamlit dashboard
notebooks/01_sql_python_ml.ipynb  SQL connection, EDA, ML, recommendations
.streamlit/config.toml     Dashboard theme
pipeline.py               End-to-end CLI
mysql_export.py           Optional MySQL transfer
src/ingest.py             Data download, parser and SQLite load
src/demo.py               Reproducible fictional dataset generator
src/model.py              Feature engineering and ML
src/recommend.py          Role and budget filters
sql/schema.sql            SQLite schema
sql/mysql_schema.sql      MySQL schema
sql/player_season.sql     Main feature aggregation
sql/analysis_queries.sql  10 analysis queries
tests/test_core.py        Automated regression checks
demo_preview/             Small example outputs (fictional)
```

Generated in `outputs/`: `ipl.sqlite`, `player_season.csv`, `forecast.csv`, `metrics.csv`, `feature_importance.csv`, `recommendations.csv`, `metadata.json`; demo additionally creates `demo_prices.csv`.

## Validation and limitations

```bash
python -m pytest -q
```

Build validation: two automated tests passed, all ten SQL queries executed on SQLite, and the synthetic end-to-end pipeline produced 96 matches, 22,954 deliveries, 44 players and four model metrics. Demo model results are in `demo_preview/metrics.csv` (wickets model did not beat the baseline). No real-data performance is claimed: network access prevented downloading Cricsheet during the build. Streamlit and MySQL runtime were unavailable, so verify both locally. Dashboard source was syntax-checked. Names may vary by season; Cricsheet IDs, rather than names, are used for joins. The model does not account for injuries, changing rules, international form, auction eligibility, or franchise-specific roster constraints. Some seasons/matches may be absent from the provider. Use human scouting and validated prices alongside the shortlist.

## GitHub upload

Create a new empty public repository on GitHub named `ipl-player-recommender` (do not initialize README, license or gitignore). In the extracted project folder terminal:

```bash
 git init
 git add .
 git commit -m "Build IPL player recommendation and forecasting system"
 git branch -M main
 git remote add origin https://github.com/YOUR_USERNAME/ipl-player-recommender.git
 git push -u origin main
```

Replace `YOUR_USERNAME` with your GitHub username. If Git requests identity, set `git config --global user.name "Your Name"` and `git config --global user.email "your-email@example.com"` using your details. Use Git Credential Manager/browser login or a personal access token if prompted; don't put credentials in source code. Review `git status` before committing and never upload database credentials. Add screenshots of your real-data dashboard and verified findings after running it locally.

## Interview and resume

Once you have run and understood the project, describe it as: Built a cricket recruitment analytics pipeline using SQL and Python, engineered player-season performance features from ball-by-ball data, compared Random Forest predictions with a chronological baseline, and developed a Streamlit dashboard for role-specific, budget-constrained player shortlisting. Include actual data volumes and model metrics only after running real data and verifying the results. Be prepared to explain CTEs, data leakage, MAE, role percentiles and why price is treated as a scenario input.
