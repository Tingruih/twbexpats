"""球員頁，以及它載入的逐年內容檔與逐球紀錄檔。"""

import datetime

from ...constants import PITCH_TYPE_DISPLAY
from ...db.bundles import load_role_game_logs
from ...db.play_videos import load_video_map
from ...util.dates import parse_date
from ..fields.tables import HERO_STRIP, PITCH_LOG, client_field
from ..groups import TAIWAN
from ..parts import PartRenderer, render_panels
from ..pitch_log import write_pitch_log_files
from ..seo import player_description, player_display_name, player_structured_data
from ..tabs import PLAYER_TABS
from ..urls import player_page_path
from ..views.hero import hero
from ..views.listing import last_game_date
from ..views.role_data import (
    RoleData,
    build_role_data,
    collect_fielding,
    fielding_in_role,
    logs_in_role,
)
from .common import PageUrl, Site, write_page


def _load_roles(cur, player, stats, logs, stats_by_role: dict[str, list],
                year: int) -> list[RoleData]:
    """球員頁的角色資料，主要角色在前。

    單一角色球員照舊列出全部逐場紀錄與守備；雙角色球員與成績表一樣，只列該角色的部分。
    """
    primary, *alternates = stats_by_role
    logs_by_role, fielding = {primary: logs}, collect_fielding(stats)
    if alternates:
        for role in alternates:
            logs_by_role[role] = load_role_game_logs(cur, player.mlb_id, role)
        logs_by_role = {role: logs_in_role(logs_by_role, role) for role in stats_by_role}

    game_date = parse_date(player.next_game_json.get("date"))
    upcoming = game_date is not None and game_date >= datetime.date.today()

    roles: list[RoleData] = []
    for role, role_stats in stats_by_role.items():
        roles.append(build_role_data(
            role_stats,
            logs_by_role[role],
            role,
            player,
            year,
            fielding=fielding_in_role(fielding, role) if alternates else fielding,
            next_game=player.next_game_json if upcoming else None,
            # 主要角色有當季數據（現役）時，次要角色才退回顯示最近一季；主要角色本身就空
            # （如已退役）時兩邊一致留空，避免只有切過去才有數字
            hero_fallback=bool(roles) and roles[0].hero_stat is not None,
        ))
    return roles


def _write(site: Site, player, roles: list[RoleData], path: str, is_retired: bool,
           videos_by_game: dict) -> None:
    env, out_dir = site.env, site.out_dir
    for data in roles:
        write_pitch_log_files(
            data.logs_by_year,
            out_dir,
            env.globals["base_url"],
            player.mlb_id,
            videos_by_game=videos_by_game,
            role_dir=None if data is roles[0] else data.role,
        )

    absolute_url = env.globals["absolute_url"]
    group_page = TAIWAN.retired if is_retired else TAIWAN.active
    html = env.get_template("pages/player/player.j2").render(
        hero=hero(player, roles),
        strips=HERO_STRIP,
        panels=render_panels(PartRenderer(env, out_dir, player.mlb_id), roles, PLAYER_TABS),
        page_tabs=[tab.key for tab in PLAYER_TABS],
        page_roles=[data.role for data in roles],
        client_data={
            "pitch-types": PITCH_TYPE_DISPLAY,
            "pitch-log-fields": [client_field(f) for f in PITCH_LOG],
        },
        nav_active=group_page.key,
        seo_title=f"{player_display_name(player)} 數據 | TwbExpats",
        seo_description=player_description(player),
        canonical_url=absolute_url(path),
        og_type="profile",
        structured_data=player_structured_data(absolute_url, player, is_retired),
    )
    write_page(out_dir, path, html)


def build(site: Site) -> list[PageUrl]:
    cur = site.conn.cursor()
    videos_by_game = load_video_map(cur)
    urls = []
    for player, stats, logs in site.bundles:
        is_retired = player.mlb_id in site.retired_ids
        path = player_page_path(player.mlb_id, is_retired)
        roles = _load_roles(cur, player, stats, logs, site.role_stats[player.mlb_id], site.year)
        _write(site, player, roles, path, is_retired, videos_by_game)
        urls.append(PageUrl(path, last_game_date(logs) or site.built_at.date()))
    return urls
