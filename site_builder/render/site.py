"""建置整個靜態網站：讀 DB、整理資料、渲染頁面、寫檔。"""

import datetime
import logging
import shutil
import sqlite3
from pathlib import Path

from jinja2 import Environment

from ..constants import (
    DEFAULT_ROSTER_FILE,
    PITCH_TYPE_DISPLAY,
    PROJECT_ROOT,
    SEASON_YEAR,
    SITE_URL,
    SRC_DIR,
)
from ..db.bundles import load_player_bundle, load_role_game_logs
from ..db.play_videos import load_video_map
from ..db.players import warn_orphaned_players
from ..db.schema import init_db
from ..league_constant.batting import BattingConstants
from ..roster import is_active_player, parse_roster_from_file
from ..stats.advanced.wrc_plus import annotate_wrc_plus
from ..util.dates import TW_TZ, parse_date
from .assets import collect_assets, import_map, write_assets
from .env import create_jinja_env
from .fields.tables import CARD_STRIP, HERO_STRIP, PITCH_LOG, client_field
from .groups import TAIWAN, ListPage
from .parts import PartRenderer, render_panels, validate_tabs
from .pitch_log import write_pitch_log_files
from .seo import (
    list_structured_data,
    player_description,
    player_display_name,
    player_structured_data,
    write_robots,
    write_sitemap,
)
from .tabs import TABS
from .urls import STATIC_PATH, player_page_path
from .views.hero import hero
from .views.listing import active_cards, last_game_date, retired_cards
from .views.role_data import (
    RoleData,
    build_role_data,
    collect_fielding,
    fielding_in_role,
    logs_in_role,
    prepare_role_stats,
)

logger = logging.getLogger(__name__)

# GitHub Pages 看到這個檔案就不用 Jekyll 處理；也用來辨認資料夾是不是本程式產生的
OUTPUT_MARKER = ".nojekyll"


def _check_output_dir(out_dir: Path) -> None:
    """輸出資料夾會整個刪除重建，不是前次輸出時結束程式，避免 ``--output .`` 刪掉專案。"""
    if PROJECT_ROOT.is_relative_to(out_dir):
        raise SystemExit(f"Error: refusing to delete '{out_dir}': it contains the project.")
    if not out_dir.exists() or (out_dir / OUTPUT_MARKER).is_file():
        return
    if not out_dir.is_dir() or any(out_dir.iterdir()):
        raise SystemExit(
            f"Error: refusing to delete '{out_dir}': it was not created by a previous build. "
            "Choose another --output, or remove it yourself."
        )


def _open_database(db_path: str) -> sqlite3.Connection:
    """開啟 DB；檔案不存在或從未 sync 時結束程式，不動到既有的輸出資料夾。"""
    # sqlite3.connect 遇到不存在的路徑會默默建立空檔，所以要先檢查檔案
    if not Path(db_path).is_file():
        raise SystemExit(
            f"Error: database '{db_path}' not found. Run 'python build.py sync' first."
        )
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # 只含 CREATE TABLE IF NOT EXISTS：讓加入新的快取表之前建立的 DB 也能直接 build
    init_db(conn)

    # init_db 之後表一定存在，改看有沒有資料：sync 對每位名冊球員都會寫 players 列
    # （不論有無出賽），整張表為空代表 DB 從未成功 sync
    if not conn.execute("SELECT 1 FROM players LIMIT 1").fetchone():
        conn.close()
        raise SystemExit(
            f"Error: database '{db_path}' has no players. "
            "Run 'python build.py sync' first."
        )
    return conn


def _load_bundles(conn: sqlite3.Connection, roster_ids: set[int]) -> list:
    """名冊球員的 ``(player, stats, logs)``；名冊為空時載入全部。"""
    cur = conn.cursor()
    if roster_ids:
        placeholders = ",".join("?" * len(roster_ids))
        cur.execute(
            f"SELECT * FROM players WHERE mlb_id IN ({placeholders}) ORDER BY name_en",
            list(roster_ids),
        )
    else:
        cur.execute("SELECT * FROM players ORDER BY name_en")
    rows = cur.fetchall()
    if roster_ids:
        warn_orphaned_players(conn, roster_ids)
    return [load_player_bundle(cur, row) for row in rows]


def _write_page(out_dir: Path, path: str, html: str) -> None:
    """寫成 ``<path>index.html``：GitHub Pages 與 http.server 都能用沒有副檔名的網址開啟。"""
    target = out_dir / path
    target.mkdir(parents=True, exist_ok=True)
    (target / "index.html").write_text(html, encoding="utf-8")


def _write_list_page(env: Environment, out_dir: Path, page: ListPage, cards: list[dict],
                     structured_data=None) -> None:
    html = env.get_template("pages/list/list.j2").render(
        page=page,
        cards=cards,
        strips=CARD_STRIP,
        nav_active=page.key,
        seo_title=page.seo_title,
        seo_description=page.seo_description,
        canonical_url=env.globals["absolute_url"](page.path),
        structured_data=structured_data,
    )
    _write_page(out_dir, page.path, html)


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


def _write_player_page(env: Environment, out_dir: Path, player, roles: list[RoleData],
                       is_retired: bool, videos_by_game: dict) -> None:
    for data in roles:
        write_pitch_log_files(
            data.logs_by_year,
            out_dir,
            env.globals["base_url"],
            player.mlb_id,
            videos_by_game=videos_by_game,
            role_dir=None if data is roles[0] else data.role,
        )

    path = player_page_path(player.mlb_id, is_retired)
    absolute_url = env.globals["absolute_url"]
    group_page = TAIWAN.retired if is_retired else TAIWAN.active
    html = env.get_template("pages/player/player.j2").render(
        hero=hero(player, roles),
        strips=HERO_STRIP,
        panels=render_panels(PartRenderer(env, out_dir, player.mlb_id), roles),
        page_tabs=[tab.key for tab in TABS],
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
    _write_page(out_dir, path, html)


def build_static_site(
    db_path: str,
    output_dir: str,
    base_url: str = "/",
    roster_file: str | None = None,
    update_constants: bool = False,
    site_url: str = SITE_URL,
):
    """Build the complete static site from SQLite data.

    Only renders players whose MLB IDs appear in ``roster_file``.  If
    ``roster_file`` is None the default roster path is used so stale DB
    entries left over from ID changes are never published to the site.

    ``update_constants`` forces a fresh scrape of tjstats.ca for the wRC+
    park-factor/league-constant cache, overwriting any cached values for the
    seasons involved (see ``league_constant.batting``).

    ``base_url`` 是站內連結前綴（本機預覽用 ``/``）；``site_url`` 是對外正式網址，
    只用於 canonical/og:url/sitemap/robots/JSON-LD，本機 build 也指向正式站。

    會刪除並重建 ``output_dir``；不是前次輸出的資料夾會拒絕（``_check_output_dir``）。
    """
    roster_ids = {
        p["mlb_id"] for p in parse_roster_from_file(roster_file or str(DEFAULT_ROSTER_FILE))
    }
    # 「當季」與 sync 端同一個定義（constants.SEASON_YEAR）
    year = SEASON_YEAR

    # 以下檢查必須在刪除 out_dir 之前：DB 不可用或登記表有錯時保留上一次的 dist/
    out_dir = Path(output_dir).resolve()
    _check_output_dir(out_dir)
    conn = _open_database(db_path)
    assets = collect_assets(SRC_DIR)
    env = create_jinja_env(base_url=base_url, site_url=site_url, asset_version=assets.version)
    validate_tabs(PartRenderer(env, out_dir, owner=None))

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    # 最先寫入：中途失敗時，下次 build 仍認得這是自己的輸出
    (out_dir / OUTPUT_MARKER).write_text("", encoding="utf-8")
    write_assets(assets, out_dir / STATIC_PATH)

    page_url, absolute_url = env.globals["page_url"], env.globals["absolute_url"]
    now = datetime.datetime.now(TW_TZ)
    env.globals.update(
        build_time=now.strftime("%Y-%m-%d %H:%M"),
        import_map=import_map(assets, page_url, STATIC_PATH),
        preload_modules=assets.preload_modules,
        component_modules={
            name: {device: page_url(STATIC_PATH + path) for device, path in entries.items()}
            for name, entries in assets.components().items()
        },
    )

    bundles = _load_bundles(conn, roster_ids)
    cur = conn.cursor()
    videos_by_game = load_video_map(cur)

    # 必須在下面的角色投影之前：雙角色球員次要角色檢視的列從這時的原始列
    # 複製，才會帶著 wRC+（wRC+ 只讀打擊欄位，不受投影影響）。
    annotate_wrc_plus(
        bundles, BattingConstants(conn, force_refresh=update_constants).for_level
    )
    role_stats = [prepare_role_stats(player, stats) for player, stats, _ in bundles]

    # 現役：當季有成績列，或當年有異動紀錄；其餘列在退役頁
    active, retired = [], []
    for bundle in bundles:
        (active if is_active_player(bundle[0], bundle[1], year) else retired).append(bundle)
    retired_ids = {player.mlb_id for player, _, _ in retired}

    cards = active_cards(active, year)
    _write_list_page(env, out_dir, TAIWAN.active, cards,
                     structured_data=list_structured_data(absolute_url, TAIWAN.active, cards))
    _write_list_page(env, out_dir, TAIWAN.retired, retired_cards(retired))

    for (player, stats, logs), stats_by_role in zip(bundles, role_stats):
        roles = _load_roles(cur, player, stats, logs, stats_by_role, year)
        _write_player_page(env, out_dir, player, roles, player.mlb_id in retired_ids,
                           videos_by_game)
    conn.close()

    (out_dir / "404.html").write_text(env.get_template("pages/not-found/not-found.j2").render(), encoding="utf-8")

    today = now.date()
    sitemap_urls = [
        {"loc": absolute_url(page.path), "lastmod": today.isoformat()} for page in TAIWAN.pages
    ] + [
        {
            "loc": absolute_url(player_page_path(player.mlb_id, player.mlb_id in retired_ids)),
            "lastmod": (last_game_date(logs) or today).isoformat(),
        }
        for player, _, logs in bundles
    ]
    write_sitemap(out_dir, sitemap_urls)
    write_robots(out_dir, absolute_url("sitemap.xml"))

    logger.info("Built %d player pages + index to %s", len(bundles), out_dir)
