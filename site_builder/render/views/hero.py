"""球員頁最上方的摘要：頭像、姓名、所屬球隊、投打習慣與關鍵數據。"""

from ...levels import level_display
from ...positions import BATTER, PITCHER
from ..seo import player_display_name, player_short_name
from ..urls import headshot_cdn_urls
from .role_data import RoleData
from .rows import with_record

ROLE_LABELS = {PITCHER: "投手", BATTER: "打者"}


def _hand(player, role: str) -> str:
    """投打習慣：投手如 ``RHP``，打者如 ``L``；API 沒有打擊側時顯示 ``?``。"""
    if role == PITCHER:
        return f"{(player.pitch_hand or 'R')[:1]}HP"
    return (player.bat_side or "?")[:1]


def hero(player, roles: list[RoleData]) -> dict:
    """``roles[0]`` 是主要角色。兩個角色時顯示切換按鈕，取代「投打 · 守位」文字。"""
    primary = roles[0].role
    two_way = len(roles) > 1
    return {
        "name": player_short_name(player),
        "name_en": player.name_en,
        "full_name": player_display_name(player),
        "initial": player.name_en[:1],
        "headshots": headshot_cdn_urls(player.mlb_id, player.latest_level_is_mlb),
        "level": level_display(player.level, player.level_year),
        "team": player.team,
        "position": None if two_way else f"{_hand(player, primary)} · {player.position}",
        # 按鈕順序固定投手在左、打者在右，與主要角色無關
        "switch": [
            {"role": role, "label": ROLE_LABELS[role], "hand": _hand(player, role)}
            for role in (PITCHER, BATTER)
        ] if two_way else [],
        "strips": [
            {"role": d.role, "values": with_record(d.hero_stat), "year": d.hero_year}
            for d in roles if d.hero_stat
        ],
    }
