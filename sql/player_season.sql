-- Portable SQL: SQLite and MySQL 8+. Aggregate batting and bowling separately.
WITH bat_match AS (
 SELECT m.season,d.match_id,d.batter_id AS player_id,
 SUM(d.batter_runs) AS runs,SUM(d.balls_faced) AS balls,
 SUM(d.boundary) AS boundaries,
 SUM(CASE WHEN d.over_number<=6 THEN d.batter_runs ELSE 0 END) AS pp_runs,
 SUM(CASE WHEN d.over_number<=6 THEN d.balls_faced ELSE 0 END) AS pp_balls,
 SUM(CASE WHEN d.over_number>=16 THEN d.batter_runs ELSE 0 END) AS death_runs,
 SUM(CASE WHEN d.over_number>=16 THEN d.balls_faced ELSE 0 END) AS death_balls
 FROM deliveries d JOIN matches m ON m.match_id=d.match_id
 GROUP BY m.season,d.match_id,d.batter_id
), bat AS (
 SELECT season,player_id,COUNT(*) AS bat_innings,SUM(runs) AS runs,SUM(balls) AS balls,
 SUM(boundaries) AS boundaries,SUM(pp_runs) AS pp_runs,SUM(pp_balls) AS pp_balls,
 SUM(death_runs) AS death_runs,SUM(death_balls) AS death_balls,
 AVG(1.0*runs*runs)-AVG(1.0*runs)*AVG(1.0*runs) AS run_variance
 FROM bat_match GROUP BY season,player_id
), bowl AS (
 SELECT m.season,d.bowler_id AS player_id,COUNT(DISTINCT d.match_id) AS bowl_innings,
 SUM(d.legal_ball) AS legal_balls,SUM(d.bowler_runs) AS conceded,SUM(d.bowler_wickets) AS wickets,
 SUM(CASE WHEN d.over_number>=16 THEN d.legal_ball ELSE 0 END) AS death_legal,
 SUM(CASE WHEN d.over_number>=16 THEN d.bowler_runs ELSE 0 END) AS death_conceded,
 SUM(CASE WHEN d.over_number>=16 THEN d.bowler_wickets ELSE 0 END) AS death_wickets
 FROM deliveries d JOIN matches m ON m.match_id=d.match_id GROUP BY m.season,d.bowler_id
), outs AS (
 SELECT m.season,o.player_id,COUNT(*) AS dismissals FROM dismissals o JOIN deliveries d ON d.delivery_id=o.delivery_id JOIN matches m ON m.match_id=d.match_id GROUP BY m.season,o.player_id
), keys_all AS (
 SELECT season,player_id FROM bat UNION SELECT season,player_id FROM bowl
)
SELECT k.season,k.player_id,p.player_name,
 COALESCE(b.bat_innings,0) AS bat_innings,COALESCE(b.runs,0) AS runs,COALESCE(b.balls,0) AS balls,
 COALESCE(b.boundaries,0) AS boundaries,COALESCE(b.pp_runs,0) AS pp_runs,COALESCE(b.pp_balls,0) AS pp_balls,
 COALESCE(b.death_runs,0) AS death_runs,COALESCE(b.death_balls,0) AS death_balls,COALESCE(b.run_variance,0) AS run_variance,
 COALESCE(o.dismissals,0) AS dismissals,
 COALESCE(w.bowl_innings,0) AS bowl_innings,COALESCE(w.legal_balls,0) AS legal_balls,COALESCE(w.conceded,0) AS conceded,COALESCE(w.wickets,0) AS wickets,
 COALESCE(w.death_legal,0) AS death_legal,COALESCE(w.death_conceded,0) AS death_conceded,COALESCE(w.death_wickets,0) AS death_wickets
FROM keys_all k JOIN players p ON p.player_id=k.player_id
LEFT JOIN bat b ON b.player_id=k.player_id AND b.season=k.season
LEFT JOIN bowl w ON w.player_id=k.player_id AND w.season=k.season
LEFT JOIN outs o ON o.player_id=k.player_id AND o.season=k.season
ORDER BY k.season,k.player_id;
