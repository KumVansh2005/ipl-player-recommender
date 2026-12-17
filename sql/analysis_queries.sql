-- Run queries independently on SQLite or MySQL 8+.
-- 1. Data quality and coverage
SELECT season,COUNT(*) AS matches FROM matches GROUP BY season ORDER BY season;
-- 2. Total runs and strike rate (sample size threshold)
SELECT p.player_name,SUM(d.batter_runs) AS runs,ROUND(100.0*SUM(d.batter_runs)/NULLIF(SUM(d.balls_faced),0),2) AS strike_rate
FROM deliveries d JOIN players p ON p.player_id=d.batter_id GROUP BY p.player_id,p.player_name HAVING SUM(d.balls_faced)>=100 ORDER BY runs DESC LIMIT 20;
-- 3. Death bowling economy
SELECT p.player_name,SUM(d.bowler_wickets) AS wickets,ROUND(6.0*SUM(d.bowler_runs)/NULLIF(SUM(d.legal_ball),0),2) AS economy
FROM deliveries d JOIN players p ON p.player_id=d.bowler_id WHERE d.over_number BETWEEN 16 AND 20 GROUP BY p.player_id,p.player_name HAVING SUM(d.legal_ball)>=60 ORDER BY economy LIMIT 20;
-- 4. Powerplay strike rate
SELECT p.player_name,ROUND(100.0*SUM(d.batter_runs)/NULLIF(SUM(d.balls_faced),0),2) AS sr FROM deliveries d JOIN players p ON p.player_id=d.batter_id WHERE d.over_number<=6 GROUP BY p.player_id,p.player_name HAVING SUM(d.balls_faced)>=60 ORDER BY sr DESC LIMIT 20;
-- 5. Season ranking: DENSE_RANK
WITH season_runs AS (SELECT m.season,d.batter_id,SUM(d.batter_runs) AS runs FROM deliveries d JOIN matches m ON m.match_id=d.match_id GROUP BY m.season,d.batter_id), ranked AS (SELECT *,DENSE_RANK() OVER(PARTITION BY season ORDER BY runs DESC) AS rank_no FROM season_runs)
SELECT r.season,p.player_name,r.runs,r.rank_no FROM ranked r JOIN players p ON p.player_id=r.batter_id WHERE r.rank_no<=5 ORDER BY r.season,r.rank_no;
-- 6. Year-on-year growth: LAG and gap guard
WITH s AS (SELECT m.season,d.batter_id,SUM(d.batter_runs) AS runs FROM deliveries d JOIN matches m ON m.match_id=d.match_id GROUP BY m.season,d.batter_id), prev AS (SELECT *,LAG(runs) OVER(PARTITION BY batter_id ORDER BY season) AS previous_runs,LAG(season) OVER(PARTITION BY batter_id ORDER BY season) AS previous_season FROM s)
SELECT p.player_name,season,runs,previous_runs,runs-previous_runs AS run_change FROM prev JOIN players p ON p.player_id=prev.batter_id WHERE season=previous_season+1 ORDER BY run_change DESC;
-- 7. Phase breakdown
SELECT CASE WHEN over_number<=6 THEN 'Powerplay' WHEN over_number<=15 THEN 'Middle' ELSE 'Death' END AS phase,SUM(batter_runs) AS runs,ROUND(100.0*SUM(batter_runs)/NULLIF(SUM(balls_faced),0),2) AS sr FROM deliveries GROUP BY CASE WHEN over_number<=6 THEN 'Powerplay' WHEN over_number<=15 THEN 'Middle' ELSE 'Death' END;
-- 8. Batter versus bowler matchup
SELECT p.player_name AS batter,b.player_name AS bowler,SUM(d.batter_runs) AS runs,SUM(d.balls_faced) AS balls,ROUND(100.0*SUM(d.batter_runs)/NULLIF(SUM(d.balls_faced),0),2) AS sr FROM deliveries d JOIN players p ON p.player_id=d.batter_id JOIN players b ON b.player_id=d.bowler_id GROUP BY p.player_id,p.player_name,b.player_id,b.player_name HAVING SUM(d.balls_faced)>=30 ORDER BY sr DESC LIMIT 30;
-- 9. Above-average match innings: CTE
WITH i AS (SELECT match_id,batter_id,SUM(batter_runs) AS runs FROM deliveries GROUP BY match_id,batter_id) SELECT p.player_name,i.match_id,i.runs FROM i JOIN players p ON p.player_id=i.batter_id WHERE i.runs>(SELECT AVG(runs) FROM i) ORDER BY i.runs DESC LIMIT 30;
-- 10. Boundary contribution
SELECT p.player_name,ROUND(100.0*SUM(CASE WHEN boundary=1 THEN batter_runs ELSE 0 END)/NULLIF(SUM(batter_runs),0),2) AS boundary_run_pct FROM deliveries JOIN players p ON p.player_id=batter_id GROUP BY p.player_id,p.player_name HAVING SUM(batter_runs)>=100 ORDER BY boundary_run_pct DESC;
