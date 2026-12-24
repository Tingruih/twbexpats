"""球員列表頁（現役、退役）的卡片資料。"""

from typing import Optional

from ...levels import level_display, level_rank
from ...positions import primary_role
from ...stats.core.career import compute_career
from ...stats.core.selectors import has_appearance, highest_level_row
from ..seo import player_display_name
from ..urls import headshot_cdn_urls, player_page_path
from .role_data import pick_display_stat
from .rows import with_record


def last_game_date(logs):
    """最近一場比賽的日期；``logs`` 已依日期新到舊排序，沒有紀錄時為 None。"""
    return next((log.date for log in logs if log.date), None)


def _card(player, *, is_retired: bool, level: Optional[str], subtitle: str,
          stat: Optional[dict], empty: str, last_game) -> dict:
    return {
        "path": player_page_path(player.mlb_id, is_retired),
        "full_name": player_display_name(player),
        "name": player.name_tw or player.name_en,
        "initial": player.name_en[:1],
        "headshots": headshot_cdn_urls(player.mlb_id, player.latest_level_is_mlb),
        "level": level,
        "subtitle": subtitle,
        "role": primary_role(player.position),
        "stat": with_record(stat) if stat else None,
        "empty": empty,
        # 沒有出賽的球員依「最近出賽」排序時排在最後
        "last_game": last_game.isoformat() if last_game else "0000-00-00",
    }


def active_cards(bundles, year: int) -> list[dict]:
    """現役球員：顯示本季成績，依目前層級排序。"""
    cards = []
    for player, stats, logs in sorted(bundles, key=lambda b: level_rank(b[0].level)):
        current = sorted(
            (s for s in stats if s.year == year and has_appearance(s)),
            key=lambda s: s.level_order,
        )
        cards.append(_card(
            player,
            is_retired=False,
            level=level_display(player.level, player.level_year),
            subtitle=player.position,
            stat=pick_display_stat(current, player),
            empty=f"{year} 尚無出賽紀錄",
            last_game=last_game_date(logs),
        ))
    return cards


def retired_cards(bundles) -> list[dict]:
    """已離隊球員：顯示生涯合計與生涯最高層級，層級高的在前、同層級最近出賽的在前。

    層級名稱用達到該層級那一年的名稱（2018 年的 High-A 顯示 ``A(Adv)``，不是 ``A+``）。
    """
    ranked = []
    for player, stats, logs in bundles:
        best = highest_level_row(stats)     # 沒有任何成績列時為 None，不顯示層級
        level = best.sport_level if best else None
        career = compute_career(stats, primary_role(player.position))
        years = career["years_range"] if career else ""
        last_game = last_game_date(logs)
        card = _card(
            player,
            is_retired=True,
            level=level_display(level, best.year) if best else None,
            subtitle=f"{player.position} · {years}" if years else player.position,
            stat=career,
            empty="無生涯紀錄",
            last_game=last_game,
        )
        ranked.append(((level_rank(level), -(last_game.toordinal() if last_game else 0)), card))
    return [card for _, card in sorted(ranked, key=lambda r: r[0])]
