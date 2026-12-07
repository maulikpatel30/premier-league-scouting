-- Percentile rank of each player against others in the same position group (0-100).
CREATE OR REPLACE VIEW percentiles AS
SELECT player_id, player, team, team_finish, position_group, minutes,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY position_group ORDER BY npxg_90), 0)          AS pct_npxg,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY position_group ORDER BY xa_90), 0)            AS pct_xa,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY position_group ORDER BY key_passes_90), 0)    AS pct_key_passes,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY position_group ORDER BY prog_passes_90), 0)   AS pct_prog_passes,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY position_group ORDER BY prog_carries_90), 0)  AS pct_prog_carries,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY position_group ORDER BY dribbles_90), 0)      AS pct_dribbles,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY position_group ORDER BY ball_wins_90), 0)     AS pct_ball_wins,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY position_group ORDER BY pressures_90), 0)     AS pct_pressures,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY position_group ORDER BY aerials_won_90), 0)   AS pct_aerials,
       ROUND(100 * PERCENT_RANK() OVER (PARTITION BY position_group ORDER BY pass_completion_pct), 0) AS pct_pass_completion
FROM per90;
