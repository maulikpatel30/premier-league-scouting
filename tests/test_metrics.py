from src.analysis import connect
from src.build_dataset import clock, in_box, is_progressive


def test_progressive_pass_definition():
    assert is_progressive([60, 40], [100, 40])      # big move toward goal
    assert not is_progressive([60, 40], [62, 40])   # tiny move
    assert not is_progressive([10, 40], [40, 40])   # ends in own half


def test_box_and_clock():
    assert in_box([110, 40]) and not in_box([90, 40])
    assert clock("45:30", 0) == 45.5 and clock(None, 93.0) == 93.0


def test_known_2015_16_facts():
    con = connect()
    top = con.execute("SELECT player, goals FROM players ORDER BY goals DESC LIMIT 1").fetchone()
    assert top == ("Harry Kane", 25)  # Golden Boot 2015-16
    champ = con.execute("SELECT team FROM players WHERE team_finish = 1 LIMIT 1").fetchone()[0]
    assert champ == "Leicester City"


def test_minutes_are_realistic():
    con = connect()
    total = con.execute("SELECT SUM(minutes) FROM players").fetchone()[0]
    # 380 matches x 22 players x ~94 minutes
    assert 760_000 < total < 810_000
