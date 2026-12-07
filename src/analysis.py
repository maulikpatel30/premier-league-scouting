"""Run the SQL scouting analysis in DuckDB and export results.

    python -m src.analysis
"""
from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
VIEWS = ["per90", "percentiles", "q1_top_attackers", "q2_hidden_gems", "q3_finishing", "q4_ball_winners", "q5_team_style"]


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute(f"CREATE TABLE players AS SELECT * FROM read_csv_auto('{PROCESSED / 'player_season_totals.csv'}')")
    for sql in sorted((ROOT / "sql").glob("*.sql")):
        con.execute(sql.read_text())
    return con


def main() -> None:
    REPORTS.mkdir(exist_ok=True)
    con = connect()
    for view in VIEWS:
        con.execute(f"COPY (SELECT * FROM {view}) TO '{REPORTS / (view + '.csv')}' (HEADER)")
    for view in VIEWS[2:]:
        print(f"\n== {view}")
        print(con.sql(f"SELECT * FROM {view} LIMIT 8"))


if __name__ == "__main__":
    main()
