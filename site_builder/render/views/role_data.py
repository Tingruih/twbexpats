"""球員頁資料的來源：``RoleData``（一位球員、一個角色），以及投打資料的分組規則。"""

import copy
from dataclasses import dataclass
from typing import Any, Optional

from ...graph.season_trend import build_batter_trend_by_year, build_pitcher_trend_by_year
from ...positions import BATTER, PITCHER, ROLES, primary_role, project_role, role_field
from ...stats.core.annotate import annotate_computed_stats
from ...stats.core.career import compute_career, compute_year_groups
from ...stats.core.selectors import appeared_roles, has_appearance
from ...util.numbers import safe_int
from .statcast import build_statcast_entries


@dataclass(frozen=True)
class RoleData:
    """各區塊 view 函式的輸入。年份為 key 的 dict 一律由新到舊。"""

    role: str
    player: Any
    current_year: int
    next_game: Optional[dict]
    # 成績：compute_year_groups / compute_career 的結果
    year_groups: list
    career: Optional[dict]
    season: Optional[dict]          # 本季合計，本季沒出賽時為 None
    # hero 數據列；hero_year 只在「本季沒出賽、改顯示最近一季」時有值
    hero_stat: Optional[dict]
    hero_year: Optional[int]
    fielding: list
    logs_by_year: dict
    trend_by_year: dict
    statcast_by_year: dict


def pick_display_stat(stats_current, player):
    """Pick the stat row to show on the player card / detail hero strip.

    Priority:
    1. Exact team match — handles players who've been at multiple teams at
       the same level (e.g. demoted back to a different AA club).
    2. Current level match — handles demotions where player.level has changed.
    3. Highest level with appearances — fallback / original behaviour for
       promotions where the player hasn't appeared at the new level yet.

    ``stats_current`` must already be filtered to the target year + has_appearance,
    and sorted by level_order ascending (highest level first).
    """
    if not stats_current:
        return None
    # 1. Exact current-team match
    for s in stats_current:
        if s.team_name == player.team:
            return s
    # 2. Current level match (takes the highest-level team at that level)
    for s in stats_current:
        if s.sport_level == player.level:
            return s
    # 3. Fallback: highest level played with appearances
    return stats_current[0]


def _page_roles(player, stats) -> list[str]:
    """球員頁要提供的角色檢視，主要角色在前。

    只有投打兩個角色都有出賽紀錄（``appeared_roles``）才回傳兩個角色、頁面
    才出現投手/打者切換；其餘球員只有主要角色，頁面輸出與拆分前相同。
    """
    primary = primary_role(player.position)
    appeared = set()
    for row in stats:
        appeared |= appeared_roles(row)
    if len(appeared) < len(ROLES):
        return [primary]
    return [primary] + [r for r in ROLES if r != primary]


def _row_in_role(row, role: str) -> bool:
    """某列 season_stats 是否列在 ``role`` 的檢視裡。``row`` 必須是投影前的原始列。

    先看 ``appeared_roles``（打擊 PA、投球 BF/IP）。都沒有時退回看該角色自己的
    出賽數（``gp`` / ``p_gp``）：只守備沒打席的代守（如 2021 林子偉在雙城的 1 場）
    只屬於打擊 group，不該在投手檢視多出一整排空白。兩個角色出賽數也都沒有
    （登錄在隊上但沒上場）才兩個檢視都保留，跟單一角色球員頁的行為一致。
    """
    roles = appeared_roles(row)
    if roles:
        return role in roles
    played = {r for r in ROLES if (row.get(role_field(r, "gp")) or 0) > 0}
    return role in played or not played


def prepare_role_stats(player, stats) -> dict[str, list]:
    """先用原始出賽紀錄分組，再把成績欄位投影到各角色。"""
    primary, *alternates = _page_roles(player, stats)
    by_role = {primary: stats}
    if alternates:
        by_role[primary] = [row for row in stats if _row_in_role(row, primary)]
        for role in alternates:
            rows = [copy.deepcopy(row) for row in stats if _row_in_role(row, role)]
            for row in rows:
                project_role(row, role)
            by_role[role] = rows

    # 首頁與退役頁也使用這些原始列，全部都要投影到主要角色。
    for row in stats:
        project_role(row, primary)
    return by_role


def logs_in_role(logs_by_role: dict, role: str) -> list:
    """``role`` 檢視要列的逐場紀錄（``logs_by_role``：角色 → 該角色的 game_logs）。

    每場比賽把兩個角色的 gameLog split 合成一列，交給 :func:`_row_in_role` 判斷，
    規則與成績表的列一致。gameLog API 對球員有投球的每一場都會另外回一筆
    hitting split（``gamesPlayed`` 1、``plateAppearances`` 0 等全為 0），不經過這層
    判斷的話，打者檢視會多出這些沒上場打擊的比賽（沒有逐球資料，也會讓年份/層級
    選單多出成績表沒有的選項）。只代守、代跑的野手當場沒有投球 split，仍留在打者檢視。
    """
    box_by_game: dict = {}
    for r, logs in logs_by_role.items():
        for log in logs:
            box_by_game.setdefault(log.game_id, {})[r] = log.stats_json

    def in_role(game_id) -> bool:
        box = box_by_game[game_id]
        # gameLog 端點 stats[].splits[].stat（見 docs/data_sources.md）；
        # 該場沒有這個角色的 split 時為空 dict，下面的欄位都取到 None
        hitting = box.get(BATTER, {})
        pitching = box.get(PITCHER, {})
        row = {
            "pa": safe_int(hitting.get("plateAppearances")),
            "bf": safe_int(pitching.get("battersFaced")),
            "ip": pitching.get("inningsPitched"),
            role_field(BATTER, "gp"): safe_int(hitting.get("gamesPlayed")),
            role_field(PITCHER, "gp"): safe_int(pitching.get("gamesPlayed")),
        }
        return _row_in_role(row, role)

    return [log for log in logs_by_role[role] if in_role(log.game_id)]


def fielding_in_role(fielding: list, role: str) -> list:
    """``role`` 檢視要列的守備列：依該列守位（``stats[].splits[].position.abbreviation``）
    對應的角色分到投手或打者檢視（``P`` 歸投手，其餘含 ``DH`` 歸打者）。"""
    return [f for f in fielding if primary_role(f.get("position")) == role]


def collect_fielding(stats) -> list[dict]:
    """把每一列 ``season_stats.fielding_json`` 攤平成守備列，附上年度、球隊與層級。"""
    return [
        {**entry, "year": s.year, "team_name": s.team_name, "sport_level": s.sport_level}
        for s in stats
        for entry in s.fielding_json or []
    ]


def group_logs_by_year(logs) -> dict[int, list]:
    """``{年份: 逐場紀錄}``，年份與日期都由新到舊；沒有日期的紀錄無法歸年，略過。"""
    dated = sorted((log for log in logs if log.date), key=lambda g: g.date, reverse=True)
    by_year: dict[int, list] = {}
    for log in dated:
        by_year.setdefault(log.date.year, []).append(log)
    return by_year


def _latest_rows(stats, year: Optional[int]) -> list:
    """``year`` 有出賽的成績列，層級高到低。"""
    rows = [s for s in stats if s.year == year and has_appearance(s)]
    return sorted(rows, key=lambda s: s.level_order)


def build_role_data(stats, logs, role: str, player, year: int, fielding: list,
                    next_game: Optional[dict] = None, hero_fallback: bool = False) -> RoleData:
    """組出一個角色的 ``RoleData``。

    ``stats`` 必須已經投影到 ``role``（``positions.project_role``），``logs`` 與
    ``fielding`` 必須只含該角色的列。

    ``hero_fallback``：當季沒有這個角色的出賽時，hero 數據列改顯示最近一個有
    出賽的球季，並以 ``hero_year`` 標出年份。只給次要角色用——主要角色維持
    「當季沒出賽就不顯示」，單一角色球員頁不受影響。
    """
    logs_by_year = group_logs_by_year(logs)
    build_trend = build_pitcher_trend_by_year if role == PITCHER else build_batter_trend_by_year

    stats = annotate_computed_stats(stats, role)
    year_groups = compute_year_groups(stats, role)

    current = _latest_rows(stats, year)
    hero_stat, hero_year = pick_display_stat(current, player), None
    if hero_stat is None and hero_fallback:
        hero_year = max((s.year for s in stats if has_appearance(s)), default=None)
        hero_stat = pick_display_stat(_latest_rows(stats, hero_year), player)

    # 本季合計直接取成績表的年度合計列，不另外重算（見 compute_year_groups）
    season = next((g["summary"] for g in year_groups if current and g["year"] == year), None)

    return RoleData(
        role=role,
        player=player,
        current_year=year,
        next_game=next_game,
        year_groups=year_groups,
        career=compute_career(stats, role),
        season=season,
        hero_stat=hero_stat,
        hero_year=hero_year,
        fielding=fielding,
        logs_by_year=logs_by_year,
        trend_by_year=build_trend(logs_by_year),
        statcast_by_year=dict(sorted(
            build_statcast_entries(role, stats, logs).items(), reverse=True
        )),
    )
