-- SQLite local schema. MySQL variant is in mysql_schema.sql.
DROP VIEW IF EXISTS player_season;
DROP TABLE IF EXISTS dismissals;
DROP TABLE IF EXISTS deliveries;
DROP TABLE IF EXISTS matches;
DROP TABLE IF EXISTS players;
CREATE TABLE players (player_id VARCHAR(64) PRIMARY KEY, player_name VARCHAR(150) NOT NULL);
CREATE TABLE matches (match_id VARCHAR(64) PRIMARY KEY, season INTEGER NOT NULL, match_date VARCHAR(10), venue VARCHAR(250), team1 VARCHAR(100), team2 VARCHAR(100), winner VARCHAR(100));
CREATE TABLE deliveries (delivery_id VARCHAR(100) PRIMARY KEY, match_id VARCHAR(64) NOT NULL REFERENCES matches(match_id), innings INTEGER, over_number INTEGER, batting_team VARCHAR(100), batter_id VARCHAR(64) NOT NULL REFERENCES players(player_id), bowler_id VARCHAR(64) NOT NULL REFERENCES players(player_id), batter_runs INTEGER, total_runs INTEGER, balls_faced INTEGER, legal_ball INTEGER, bowler_runs INTEGER, bowler_wickets INTEGER, boundary INTEGER);
CREATE TABLE dismissals (dismissal_id VARCHAR(120) PRIMARY KEY, delivery_id VARCHAR(100) NOT NULL REFERENCES deliveries(delivery_id), player_id VARCHAR(64) NOT NULL REFERENCES players(player_id), kind VARCHAR(50));
CREATE INDEX idx_batter ON deliveries(batter_id,match_id);
CREATE INDEX idx_bowler ON deliveries(bowler_id,match_id);
CREATE INDEX idx_season ON matches(season);
