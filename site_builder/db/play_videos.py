"""Queries for cached per-play highlight videos."""

from ..levels import MLB_KEY


def save_play_videos(cur, game_pk: int, videos: list[dict]):
    for video in videos:
        cur.execute(
            "INSERT OR REPLACE INTO play_videos "
            "(game_pk, play_id, mp4_url) VALUES (?,?,?)",
            (game_pk, video["play_id"], video["mp4_url"]),
        )


def mark_content_processed(cur, game_pk: int, videos_found: int):
    cur.execute(
        "INSERT OR REPLACE INTO game_content_processed "
        "(game_pk, videos_found) VALUES (?,?)",
        (game_pk, videos_found),
    )


def content_fetch_candidates(cur, roster_ids, retry_cutoff_date: str) -> list[int]:
    """Return MLB game_pk values that need /content fetch or retry."""
    if not roster_ids:
        return []
    ids = sorted(set(roster_ids))
    placeholders = ",".join("?" * len(ids))
    cur.execute(
        "SELECT DISTINCT g.game_id FROM game_logs g "
        "LEFT JOIN game_content_processed c ON c.game_pk = g.game_id "
        f"WHERE g.sport_level = ? AND g.player_mlb_id IN ({placeholders}) "
        "AND (c.game_pk IS NULL "
        "     OR (c.videos_found = 0 AND g.date >= ?))",
        [MLB_KEY, *ids, retry_cutoff_date],
    )
    return [row[0] for row in cur.fetchall() if row[0] is not None]


def load_video_map(cur) -> dict[int, dict[str, str]]:
    out: dict[int, dict[str, str]] = {}
    cur.execute("SELECT game_pk, play_id, mp4_url FROM play_videos")
    for game_pk, play_id, mp4_url in cur.fetchall():
        out.setdefault(game_pk, {})[play_id] = mp4_url
    return out
