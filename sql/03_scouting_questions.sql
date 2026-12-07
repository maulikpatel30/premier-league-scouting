-- Q1. Best chance creators and finishers per 90 (non-penalty xG + expected assists).
CREATE OR REPLACE VIEW q1_top_attackers AS
SELECT player, team, position_group, minutes, np_goals, assists, npxg_90, xa_90, npxg_xa_90
FROM per90
ORDER BY npxg_xa_90 DESC
LIMIT 15;

-- Q2. Hidden gems: players at bottom-half clubs (finished 11th-20th) who rank in the top 15%
--     of their position for at least two key attacking or defensive metrics.
CREATE OR REPLACE VIEW q2_hidden_gems AS
WITH flags AS (
    SELECT *,
           (pct_npxg >= 85)::INT + (pct_xa >= 85)::INT + (pct_prog_passes >= 85)::INT
         + (pct_prog_carries >= 85)::INT + (pct_ball_wins >= 85)::INT + (pct_dribbles >= 85)::INT AS elite_metrics
    FROM percentiles
)
SELECT player, team, team_finish, position_group, minutes, elite_metrics,
       pct_npxg, pct_xa, pct_prog_passes, pct_prog_carries, pct_ball_wins, pct_dribbles
FROM flags
WHERE team_finish > 10 AND elite_metrics >= 2
ORDER BY elite_metrics DESC, minutes DESC;

-- Q3. Finishing: who scored far more (or fewer) non-penalty goals than their chances were worth?
CREATE OR REPLACE VIEW q3_finishing AS
SELECT player, team, minutes, np_goals, ROUND(npxg, 1) AS npxg, goals_minus_xg
FROM per90
WHERE npxg >= 4
ORDER BY goals_minus_xg DESC;

-- Q4. Best ball-winning midfielders (tackles won + interceptions per 90).
CREATE OR REPLACE VIEW q4_ball_winners AS
SELECT player, team, minutes, tackles_won_90, interceptions_90, ball_wins_90, pressures_90
FROM per90
WHERE position_group = 'Midfielder'
ORDER BY ball_wins_90 DESC
LIMIT 10;

-- Q5. How did Leicester play compared with the rest of the league? Team-level shares.
CREATE OR REPLACE VIEW q5_team_style AS
SELECT team, team_finish,
       ROUND(SUM(npxg), 1)                                         AS team_npxg,
       SUM(np_goals)                                               AS team_np_goals,
       ROUND(100.0 * SUM(passes_completed) / SUM(passes), 1)        AS pass_completion_pct,
       SUM(passes)                                                 AS passes,
       SUM(tackles_won + interceptions)                            AS ball_wins,
       SUM(pressures)                                              AS pressures,
       ROUND(SUM(npxg) / NULLIF(SUM(np_shots), 0), 3)              AS xg_per_shot
FROM players
GROUP BY team, team_finish
ORDER BY team_finish;
