-- Per-90-minute rates, so players with different playing time can be compared fairly.
-- Only outfield players with at least 900 minutes (10 full matches).
CREATE OR REPLACE VIEW per90 AS
SELECT player_id, player, team, team_finish, position_group, main_position, minutes, appearances,
       goals, np_goals, assists, npxg, xa,
       ROUND(np_goals          * 90.0 / minutes, 3) AS np_goals_90,
       ROUND(npxg              * 90.0 / minutes, 3) AS npxg_90,
       ROUND(xa                * 90.0 / minutes, 3) AS xa_90,
       ROUND((npxg + xa)       * 90.0 / minutes, 3) AS npxg_xa_90,
       ROUND(np_shots          * 90.0 / minutes, 2) AS shots_90,
       ROUND(key_passes        * 90.0 / minutes, 2) AS key_passes_90,
       ROUND(progressive_passes  * 90.0 / minutes, 2) AS prog_passes_90,
       ROUND(progressive_carries * 90.0 / minutes, 2) AS prog_carries_90,
       ROUND(box_passes        * 90.0 / minutes, 2) AS box_passes_90,
       ROUND(dribbles_completed * 90.0 / minutes, 2) AS dribbles_90,
       ROUND(tackles_won       * 90.0 / minutes, 2) AS tackles_won_90,
       ROUND(interceptions     * 90.0 / minutes, 2) AS interceptions_90,
       ROUND((tackles_won + interceptions) * 90.0 / minutes, 2) AS ball_wins_90,
       ROUND(pressures         * 90.0 / minutes, 2) AS pressures_90,
       ROUND(recoveries        * 90.0 / minutes, 2) AS recoveries_90,
       ROUND(aerials_won       * 90.0 / minutes, 2) AS aerials_won_90,
       ROUND(100.0 * passes_completed / NULLIF(passes, 0), 1) AS pass_completion_pct,
       ROUND(np_goals - npxg, 2) AS goals_minus_xg
FROM players
WHERE minutes >= 900 AND position_group <> 'Goalkeeper';
