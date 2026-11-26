"""game_logs pitch-cache queries."""

from ..constants import REGULAR_SEASON_GAME_TYPE
from ..util.json import loads_json_list


def load_all_pitches_for_player(cur, mlb_id: int, role: str) -> dict[tuple, list[dict]]:
    """Return {(year, sport_level): [pitch_dict, ...]} merged across all cached games.

    Only ``game_logs`` rows of ``role`` (``positions.PITCHER`` / ``BATTER``):
    a two-way player's pitches as a pitcher and pitches seen as a batter live in
    separate rows and must never be pooled into one Statcast aggregate.

    ``sport_level`` is the tier key on both game_logs and season_stats (both
    written through ``levels.sport_to_tier_key``), so the returned keys match
    season_stats rows directly.  Rows without a level are left out: there is no
    season_stats row to attach them to, and ``sync/players.py`` already logs a
    warning when the gameLog API omits ``sport``.

    Regular season only: these aggregates land in season_stats next to the
    yearByYear numbers, which are regular-season-only too.
    """
    cur.execute(
        "SELECT date, sport_level, pitches_json FROM game_logs "
        "WHERE player_mlb_id = ? AND role = ? AND game_type = ? "
        # '[]' = 尚未抓取，或該球員這場以該角色沒有投到/看到任何一球
        "AND pitches_json != '[]' "
        # 沒有層級就無法對應到 season_stats 的哪一列；寫入端會記 warning
        "AND sport_level != ''",
        (mlb_id, role, REGULAR_SEASON_GAME_TYPE),
    )
    by_year_level: dict[tuple, list[dict]] = {}
    for date_str, sport_level, pitches_json in cur.fetchall():
        # date 來自 gameLog 的 splits[].date（YYYY-MM-DD），sync/players.py 不寫缺日期的 split
        yr = int(date_str[:4])
        pitches = loads_json_list(pitches_json)
        # pitches_json 無法解析成 list
        if not pitches:
            continue
        by_year_level.setdefault((yr, sport_level), []).extend(pitches)
    return by_year_level
