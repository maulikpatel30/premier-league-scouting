# Premier League Scouting Dashboard (2015-16)

A player scouting analysis built from **StatsBomb event data**: every pass, shot, tackle, carry and pressure in all 380 matches of the 2015-16 Premier League, the season Leicester City won the title as 5000-1 outsiders.

Raw events (about 1 GB of JSON) are turned into per-player season totals in Python, analysed with **SQL in DuckDB**, and presented in an **interactive dashboard**.

**[Open the live dashboard](https://maulikpatel30.github.io/premier-league-scouting/dashboard/)** (hosted on GitHub Pages).

## Business questions

1. **How did Leicester win?** Compare team playing styles across the league.
2. **Who are the best chance creators and finishers** once playing time is accounted for (per 90 minutes)?
3. **Who are the hidden gems?** Elite performers at clubs in the bottom half, the players a scouting department would shortlist.
4. **Who finished their chances better than expected?** Goals compared with expected goals (xG).
5. **Who are the best ball-winning midfielders?**

## Key findings

- **Leicester won without the ball.** They ranked **18th of 20 in passes** (14,194) and 18th in pass completion (68.9%), but **1st in ball wins** (1,025 tackles won plus interceptions). Their average shot was also the highest-quality chance in the league (0.110 xG per shot).
- **N'Golo Kanté** made 164 tackles and 110 interceptions, both the most in the league, with 6.0 ball wins per 90 minutes.
- **Hidden gems:** 31 players at bottom-half clubs ranked in the top 15% of their position for at least two key metrics. The list includes **Georginio Wijnaldum** (Newcastle, 18th) and **Idrissa Gueye** (Aston Villa, 20th), who both joined bigger clubs that summer, which suggests the method finds players that real clubs value.
- **Finishing:** Sergio Agüero scored 20 non-penalty goals from 13.8 expected (+6.2), and Riyad Mahrez scored 13 from 7.5 (+5.5).
- **Best creator per 90:** Kevin De Bruyne (0.41 expected assists per 90), just ahead of Mesut Özil, who had 19 assists, the league's most.

## Dashboard

- **Team style chart:** passes against ball wins for all 20 clubs.
- **Player explorer:** choose any two of 16 per-90 metrics, filter by position and minutes, and click a player to profile them.
- **Player comparison:** percentile bars against players in the same position.
- **Hidden gems table** and **finishing chart.**

The CSV files in `reports/` load straight into Tableau or Power BI.

## Method

- **Minutes played** come from line-up data (start and end of each spell on the pitch), so substitutes and red cards are counted correctly.
- **Per-90 rates** are used only for outfield players with at least **900 minutes** (300 players), so a few good games can't top a leaderboard.
- **Percentiles** compare each player with others in the same position group (defender, midfielder, forward), using SQL window functions (`PERCENT_RANK() OVER (PARTITION BY ...)`).
- **Progressive pass or carry:** moves the ball at least 25% closer to the opponent's goal and ends in the attacking 60% of the pitch.
- **Expected goals (xG)** are StatsBomb's shot-quality model. Penalties are excluded (npxG) so penalty takers aren't over-rated. **Expected assists (xA)** is the xG of the shots a player's passes created.
- **Validation:** totals match the published 2015-16 records (Harry Kane's 25 goals, Mesut Özil's 19 assists, Leicester as champions), and total minutes are checked against 380 matches × 22 players. These are covered by tests.

## Run it

```bash
pip install -r requirements.txt
python -m src.build_dataset     # downloads and processes the event data (first run about 1 minute)
python -m src.analysis          # runs the SQL and writes reports/*.csv
python -m src.build_dashboard   # writes dashboard/index.html
pytest -q
```

## Project structure

```
src/
  build_dataset.py    raw events -> player season totals (minutes, xG, xA, passes, tackles...)
  analysis.py         runs the SQL in DuckDB and exports CSVs
  build_dashboard.py  builds the self-contained HTML dashboard
sql/
  01_per90.sql        per-90 rates
  02_percentiles.sql  position-based percentile ranks
  03_scouting_questions.sql   the five business questions as SQL views
data/processed/       player_season_totals.csv, team_table.csv
reports/              one CSV per analysis (Tableau and Power BI ready)
dashboard/            interactive dashboard
tests/
```

## Data and credits

Data: [StatsBomb Open Data](https://github.com/statsbomb/open-data), used under its non-commercial licence. Thanks to StatsBomb for making event data freely available.

## Tech

Python · pandas · DuckDB SQL (window functions, CTEs, views) · HTML/JavaScript (hand-built SVG charts) · pytest
