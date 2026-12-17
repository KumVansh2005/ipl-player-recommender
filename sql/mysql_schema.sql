-- MySQL 8+. Use an empty dedicated database; this script rebuilds its cricket tables.
DROP VIEW IF EXISTS player_season;
DROP TABLE IF EXISTS dismissals;
DROP TABLE IF EXISTS deliveries;
DROP TABLE IF EXISTS matches;
DROP TABLE IF EXISTS players;
CREATE TABLE players (player_id VARCHAR(64) PRIMARY KEY, player_name VARCHAR(150) NOT NULL);
CREATE TABLE matches (match_id VARCHAR(64) PRIMARY KEY, season INTEGER NOT NULL, match_date VARCHAR(10), venue VARCHAR(250), team1 VARCHAR(100), team2 VARCHAR(100), winner VARCHAR(100));
CREATE TABLE deliveries (delivery_id VARCHAR(100) PRIMARY KEY, match_id VARCHAR(64) NOT NULL, innings INTEGER, over_number INTEGER, batting_team VARCHAR(100), batter_id VARCHAR(64) NOT NULL, bowler_id VARCHAR(64) NOT NULL, batter_runs INTEGER, total_runs INTEGER, balls_faced INTEGER, legal_ball INTEGER, bowler_runs INTEGER, bowler_wickets INTEGER, boundary INTEGER, FOREIGN KEY(match_id) REFERENCES matches(match_id), FOREIGN KEY(batter_id) REFERENCES players(player_id), FOREIGN KEY(bowler_id) REFERENCES players(player_id));
CREATE TABLE dismissals (dismissal_id VARCHAR(120) PRIMARY KEY, delivery_id VARCHAR(100) NOT NULL, player_id VARCHAR(64) NOT NULL, kind VARCHAR(50), FOREIGN KEY(delivery_id) REFERENCES deliveries(delivery_id), FOREIGN KEY(player_id) REFERENCES players(player_id));
CREATE INDEX idx_batter ON deliveries(batter_id,match_id);
CREATE INDEX idx_bowler ON deliveries(bowler_id,match_id);
CREATE INDEX idx_season ON matches(season);
