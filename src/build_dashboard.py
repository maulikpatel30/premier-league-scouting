"""Build the self-contained interactive dashboard (dashboard/index.html) from the SQL outputs.

    python -m src.build_dashboard
"""
from __future__ import annotations

import json
from pathlib import Path

from .analysis import connect

ROOT = Path(__file__).resolve().parent.parent


def rows(con, sql: str) -> list[dict]:
    df = con.execute(sql).df()
    return json.loads(df.to_json(orient="records"))


def main() -> None:
    con = connect()
    players = rows(con, """
        SELECT p.*, c.* EXCLUDE (player_id, player, team, team_finish, position_group, minutes)
        FROM per90 p JOIN percentiles c USING (player_id)
    """)
    for p in players:
        for k in ("np_goals", "assists", "goals"):
            p[k] = int(p[k])
        for k in list(p):
            if k.startswith("pct_"):
                p[k] = int(p[k])
    keep = {"player_id", "player", "team", "team_finish", "position_group", "main_position", "minutes",
            "np_goals", "assists", "npxg", *[k for k in players[0] if k.endswith("_90") or k.startswith("pct_")],
            "pass_completion_pct"}
    players = [{k: v for k, v in p.items() if k in keep} for p in players]
    teams = rows(con, "SELECT * FROM q5_team_style")
    for t in teams:
        for k in ("passes", "ball_wins", "pressures", "team_np_goals"):
            t[k] = int(t[k])
    gems = rows(con, """SELECT g.*, p.player_id FROM q2_hidden_gems g JOIN per90 p USING (player, team)
                         ORDER BY g.elite_metrics DESC, g.minutes DESC""")
    finish = rows(con, "SELECT * FROM q3_finishing LIMIT 10")
    for f in finish:
        f["np_goals"] = int(f["np_goals"])
    total = con.execute("SELECT COUNT(*), SUM(minutes) FROM players").fetchone()
    kpis = [["380", "matches of event data"], [f"{total[0]}", "players profiled"],
            [f"{len(players)}", "outfield players with 900+ minutes"], ["16", "per-90 metrics"]]
    html = (ROOT / "dashboard" / "template.html").read_text()
    for key, val in {"__PLAYERS__": players, "__TEAMS__": teams, "__GEMS__": gems,
                     "__FINISH__": finish, "__KPIS__": kpis}.items():
        html = html.replace(key, json.dumps(val, ensure_ascii=False, separators=(",", ":")))
    (ROOT / "dashboard" / "index.html").write_text(html)
    print(f"dashboard/index.html: {len(players)} players, {len(html) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
