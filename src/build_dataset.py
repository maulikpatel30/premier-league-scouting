"""Turn StatsBomb event data (every pass, shot and tackle) into one row per player for the
2015/16 Premier League season.

    python -m src.build_dataset            # downloads ~1 GB of raw JSON on first run (cached in data/raw)
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
COMPETITION_ID, SEASON_ID = 2, 27  # Premier League 2015/16

POSITION_GROUP = {
    "Goalkeeper": "Goalkeeper",
    "Right Back": "Defender", "Left Back": "Defender", "Right Center Back": "Defender",
    "Left Center Back": "Defender", "Center Back": "Defender",
    "Right Wing Back": "Defender", "Left Wing Back": "Defender",
    "Right Defensive Midfield": "Midfielder", "Left Defensive Midfield": "Midfielder",
    "Center Defensive Midfield": "Midfielder", "Right Center Midfield": "Midfielder",
    "Left Center Midfield": "Midfielder", "Center Midfield": "Midfielder",
    "Right Midfield": "Midfielder", "Left Midfield": "Midfielder",
    "Center Attacking Midfield": "Midfielder", "Right Attacking Midfield": "Midfielder",
    "Left Attacking Midfield": "Midfielder",
    "Right Wing": "Forward", "Left Wing": "Forward", "Right Center Forward": "Forward",
    "Left Center Forward": "Forward", "Center Forward": "Forward", "Secondary Striker": "Forward",
}
GOAL = (120.0, 40.0)  # StatsBomb pitch is 120 x 80; teams always attack toward x = 120


def fetch(path: str) -> dict | list:
    local = RAW / path
    if local.exists():
        return json.loads(local.read_text())
    resp = requests.get(f"{BASE}/{path}", timeout=60)
    resp.raise_for_status()
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text(resp.text)
    return resp.json()


def clock(t: str | None, default: float) -> float:
    if not t:
        return default
    m, s = t.split(":")
    return int(m) + int(s) / 60


def dist_to_goal(loc) -> float:
    return ((GOAL[0] - loc[0]) ** 2 + (GOAL[1] - loc[1]) ** 2) ** 0.5


def is_progressive(start, end) -> bool:
    """Moves the ball at least 25% closer to the opponent's goal (a common analytics definition),
    and ends in the attacking 60% of the pitch."""
    return end[0] >= 48 and dist_to_goal(end) <= 0.75 * dist_to_goal(start)


def in_box(loc) -> bool:
    return loc[0] >= 102 and 18 <= loc[1] <= 62


def process_match(match: dict) -> tuple[dict, dict]:
    mid = match["match_id"]
    events = fetch(f"events/{mid}.json")
    lineups = fetch(f"lineups/{mid}.json")
    end_of_match = max(e["minute"] + e["second"] / 60 for e in events)

    stats: dict[int, Counter] = defaultdict(Counter)
    info: dict[int, dict] = {}
    for team in lineups:
        for p in team["lineup"]:
            mins, pos_mins = 0.0, Counter()
            for pos in p["positions"]:
                start = clock(pos["from"], 0.0)
                stop = clock(pos["to"], end_of_match)
                mins += max(stop - start, 0)
                pos_mins[pos["position"]] += max(stop - start, 0)
            if mins <= 0:
                continue
            stats[p["player_id"]]["minutes"] += mins
            stats[p["player_id"]]["appearances"] += 1
            stats[p["player_id"]]["starts"] += int(any(x["start_reason"] == "Starting XI" for x in p["positions"]))
            info[p["player_id"]] = {"player": p.get("player_nickname") or p["player_name"],
                                    "full_name": p["player_name"], "team": team["team_name"],
                                    "country": (p.get("country") or {}).get("name"),
                                    "positions": pos_mins}

    shot_xg = {e["id"]: e["shot"].get("statsbomb_xg", 0) for e in events if e["type"]["name"] == "Shot"}
    for e in events:
        pid = (e.get("player") or {}).get("id")
        if pid is None or pid not in stats:
            continue
        s, t = stats[pid], e["type"]["name"]
        if t == "Shot":
            sh = e["shot"]
            pen = sh["type"]["name"] == "Penalty"
            goal = sh["outcome"]["name"] == "Goal"
            s["shots"] += 1
            s["goals"] += goal
            if not pen:
                s["np_shots"] += 1
                s["np_goals"] += goal
                s["npxg"] += sh.get("statsbomb_xg", 0)
            s["shots_on_target"] += sh["outcome"]["name"] in ("Goal", "Saved", "Saved To Post")
        elif t == "Pass":
            p = e["pass"]
            if p.get("type", {}).get("name") in ("Throw-in",):
                continue
            completed = "outcome" not in p
            s["passes"] += 1
            s["passes_completed"] += completed
            if p.get("goal_assist"):
                s["assists"] += 1
            if p.get("shot_assist") or p.get("goal_assist"):
                s["key_passes"] += 1
                s["xa"] += shot_xg.get(p.get("assisted_shot_id"), 0)
            if completed:
                start, end = e["location"], p["end_location"]
                s["progressive_passes"] += is_progressive(start, end)
                s["final_third_passes"] += start[0] < 80 <= end[0]
                s["box_passes"] += (not in_box(start)) and in_box(end)
        elif t == "Carry":
            start, end = e["location"], e["carry"]["end_location"]
            s["progressive_carries"] += is_progressive(start, end) and dist_to_goal(start) - dist_to_goal(end) >= 5
        elif t == "Dribble":
            s["dribbles"] += 1
            s["dribbles_completed"] += e["dribble"]["outcome"]["name"] == "Complete"
        elif t == "Duel" and e["duel"]["type"]["name"] == "Tackle":
            s["tackles"] += 1
            s["tackles_won"] += e["duel"].get("outcome", {}).get("name") in ("Won", "Success", "Success In Play", "Success Out")
        elif t == "Duel" and e["duel"]["type"]["name"] == "Aerial Lost":
            s["aerials_lost"] += 1
        elif t == "Interception":
            s["interceptions"] += 1
        elif t == "Ball Recovery":
            s["recoveries"] += not e.get("ball_recovery", {}).get("recovery_failure", False)
        elif t == "Pressure":
            s["pressures"] += 1
        elif t == "Clearance":
            s["clearances"] += 1
            s["aerials_won"] += bool(e.get("clearance", {}).get("aerial_won"))
        elif t == "Block":
            s["blocks"] += 1
        elif t == "Miscontrol" or t == "Dispossessed":
            s["turnovers"] += 1
        if (e.get(t.lower().replace(" ", "_")) or {}).get("aerial_won"):
            if t != "Clearance":
                s["aerials_won"] += 1
    return stats, info


def team_table(matches: list[dict]) -> pd.DataFrame:
    rows = []
    for m in matches:
        h, a = m["home_team"]["home_team_name"], m["away_team"]["away_team_name"]
        hs, as_ = m["home_score"], m["away_score"]
        rows += [(h, hs, as_), (a, as_, hs)]
    t = pd.DataFrame(rows, columns=["team", "gf", "ga"])
    t["pts"] = (t.gf > t.ga) * 3 + (t.gf == t.ga)
    t = t.groupby("team").agg(points=("pts", "sum"), goals_for=("gf", "sum"), goals_against=("ga", "sum")).reset_index()
    t["goal_difference"] = t.goals_for - t.goals_against
    t = t.sort_values(["points", "goal_difference", "goals_for"], ascending=False).reset_index(drop=True)
    t.insert(0, "position", range(1, len(t) + 1))
    return t


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    matches = fetch(f"matches/{COMPETITION_ID}/{SEASON_ID}.json")
    print(f"{len(matches)} matches")
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(process_match, matches))

    total: dict[int, Counter] = defaultdict(Counter)
    info: dict[int, dict] = {}
    for stats, inf in results:
        for pid, s in stats.items():
            total[pid].update(s)
        for pid, i in inf.items():
            if pid in info:
                info[pid]["positions"] = info[pid]["positions"] + i["positions"]
                info[pid]["teams"].add(i["team"])
                info[pid]["team"] = i["team"]  # keep the most recent club
            else:
                info[pid] = {**i, "teams": {i["team"]}}

    rows = []
    for pid, s in total.items():
        i = info[pid]
        main_pos = i["positions"].most_common(1)[0][0]
        rows.append({"player_id": pid, "player": i["player"], "full_name": i["full_name"], "team": i["team"],
                     "teams": ", ".join(sorted(i["teams"])), "country": i["country"],
                     "main_position": main_pos, "position_group": POSITION_GROUP.get(main_pos, "Other"),
                     **{k: round(v, 3) if isinstance(v, float) else v for k, v in s.items()}})
    players = pd.DataFrame(rows).fillna(0)
    players["minutes"] = players["minutes"].round(0).astype(int)
    teams = team_table(matches)
    players = players.merge(teams[["team", "position"]].rename(columns={"position": "team_finish"}), on="team", how="left")
    players.sort_values(["team", "minutes"], ascending=[True, False]).to_csv(OUT / "player_season_totals.csv", index=False)
    teams.to_csv(OUT / "team_table.csv", index=False)
    print(f"{len(players)} players, {int(players['minutes'].sum()):,} minutes; champions: {teams.iloc[0]['team']}")


if __name__ == "__main__":
    main()
