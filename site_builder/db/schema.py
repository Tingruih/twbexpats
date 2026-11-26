"""Database schema initialization."""

import sqlite3


def init_db(conn: sqlite3.Connection):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS players (
            mlb_id INT NOT NULL PRIMARY KEY,
            name_en TEXT NOT NULL,
            name_tw TEXT NOT NULL DEFAULT '',
            team TEXT NOT NULL DEFAULT 'N/A',
            level TEXT NOT NULL DEFAULT 'Minors',
            level_year INTEGER,
            position TEXT NOT NULL DEFAULT '',
            height TEXT NOT NULL DEFAULT '',
            weight INTEGER,
            birth_date TEXT,
            birth_city TEXT NOT NULL DEFAULT '',
            birth_country TEXT NOT NULL DEFAULT '',
            is_active INTEGER NOT NULL DEFAULT 1,
            bat_side TEXT NOT NULL DEFAULT '',
            pitch_hand TEXT NOT NULL DEFAULT '',
            roster_status TEXT NOT NULL DEFAULT '',
            roster_status_code TEXT NOT NULL DEFAULT '',
            roster_is_active INTEGER NOT NULL DEFAULT 0,
            transactions_json TEXT NOT NULL DEFAULT '[]',
            next_game_json TEXT NOT NULL DEFAULT '{}',
            history_synced INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS season_stats (
            player_mlb_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            team_name TEXT NOT NULL,
            league_name TEXT NOT NULL DEFAULT '',
            sport_level TEXT NOT NULL DEFAULT '',
            stat_json TEXT NOT NULL DEFAULT '{}',
            fielding_json TEXT NOT NULL DEFAULT '[]',
            PRIMARY KEY(player_mlb_id, year, team_name)
        );

        CREATE TABLE IF NOT EXISTS game_logs (
            player_mlb_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            game_id INTEGER NOT NULL,
            opponent TEXT NOT NULL,
            is_home INTEGER,
            game_type TEXT NOT NULL,
            -- positions.PITCHER / positions.BATTER：gameLog API 對該角色有 split 才有這一列，
            -- 同場又投又打是兩列；stats_json、pitches_json、events_json、pbp_version 都只屬於該角色
            role TEXT NOT NULL,
            sport_level TEXT NOT NULL DEFAULT '',
            stats_json TEXT NOT NULL DEFAULT '{}',
            pitches_json TEXT NOT NULL DEFAULT '[]',
            events_json TEXT NOT NULL DEFAULT '[]',
            -- 逐球資料的抽取版本（見 constants.PBP_EXTRACT_VERSION）；0 = 尚未抓到完賽資料
            pbp_version INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(player_mlb_id, game_id, role)
        );

        CREATE TABLE IF NOT EXISTS tjstats_park_factors (
            year INTEGER NOT NULL,
            level TEXT NOT NULL,
            team_name TEXT NOT NULL,
            pf_final REAL NOT NULL,
            league TEXT NOT NULL,
            UNIQUE(year, level, team_name)
        );

        CREATE TABLE IF NOT EXISTS tjstats_league_constants (
            year INTEGER NOT NULL,
            level_code TEXT NOT NULL,
            league TEXT NOT NULL,
            lg_woba REAL NOT NULL,
            lg_r_pa REAL NOT NULL,
            UNIQUE(year, level_code, league)
        );

        CREATE TABLE IF NOT EXISTS league_fip_constants (
            year INTEGER NOT NULL,
            sport_level TEXT NOT NULL,
            league_name TEXT NOT NULL DEFAULT '',
            fip_constant REAL NOT NULL,
            lg_era REAL NOT NULL CHECK (typeof(lg_era) = 'real' AND lg_era > 0),
            UNIQUE(year, sport_level, league_name)
        );

        CREATE INDEX IF NOT EXISTS idx_season_stats_player_year
            ON season_stats(player_mlb_id, year);
        CREATE INDEX IF NOT EXISTS idx_game_logs_player_date
            ON game_logs(player_mlb_id, date);

        CREATE TABLE IF NOT EXISTS play_videos (
            game_pk INTEGER NOT NULL,
            play_id TEXT NOT NULL,
            mp4_url TEXT NOT NULL,
            UNIQUE(game_pk, play_id)
        );

        CREATE TABLE IF NOT EXISTS game_content_processed (
            game_pk INTEGER PRIMARY KEY,
            videos_found INTEGER NOT NULL DEFAULT 0
        );

        -- 過去球季的逐年抓取登記（見 db/season_fetches.py）。新表不需回填：
        -- 空表代表「全部沒抓過」，下一次執行會把每個過去球季各抓一次。
        CREATE TABLE IF NOT EXISTS season_fetches (
            source TEXT NOT NULL,
            subject TEXT NOT NULL,
            year INTEGER NOT NULL,
            PRIMARY KEY (source, subject, year)
        );
    """)
    conn.commit()
