"""建置整個靜態網站：檢查、載入共用資料、依序產生每種頁面（``pages/``）、寫 sitemap 與 robots。"""

import datetime
import logging
import shutil
import sqlite3
from pathlib import Path

from ..constants import DEFAULT_ROSTER_FILE, PROJECT_ROOT, SEASON_YEAR, SITE_URL, SRC_DIR
from ..db.bundles import load_player_bundle
from ..db.players import warn_orphaned_players
from ..db.schema import init_db
from ..league_constant.batting import BattingConstants
from ..roster import is_active_player, parse_roster_from_file
from ..stats.advanced.wrc_plus import annotate_wrc_plus
from ..util.dates import TW_TZ
from .assets import collect_assets, import_map, write_assets
from .env import create_jinja_env
from .pages import PAGES
from .pages.common import Site
from .parts import PartRenderer, validate_tabs
from .seo import write_robots, write_sitemap
from .source_rules import find_violations
from .tabs import PAGE_TABS
from .urls import STATIC_PATH
from .views.role_data import prepare_role_stats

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

    # 以下檢查必須在刪除 out_dir 之前：DB 不可用、原始檔或登記表有錯時保留上一次的 dist/
    out_dir = Path(output_dir).resolve()
    _check_output_dir(out_dir)
    conn = _open_database(db_path)
    violations = find_violations(SRC_DIR)
    if violations:
        raise SystemExit("Error: src/ 違反架構規則（見 src/CLAUDE.md）\n"
                         + "\n".join(f"  {violation}" for violation in violations))
    assets = collect_assets(SRC_DIR)
    env = create_jinja_env(base_url=base_url, site_url=site_url, asset_version=assets.version)
    for page in PAGE_TABS:
        validate_tabs(PartRenderer(env, out_dir, page, owner=None))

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
    # 必須在下面的角色投影之前：雙角色球員次要角色檢視的列從這時的原始列
    # 複製，才會帶著 wRC+（wRC+ 只讀打擊欄位，不受投影影響）。
    annotate_wrc_plus(
        bundles, BattingConstants(conn, force_refresh=update_constants).for_level
    )
    site = Site(
        env=env,
        out_dir=out_dir,
        conn=conn,
        year=year,
        built_at=now,
        bundles=bundles,
        role_stats={player.mlb_id: prepare_role_stats(player, stats)
                    for player, stats, _ in bundles},
        # 現役：當季有成績列，或當年有異動紀錄；其餘列在退役頁
        retired_ids=frozenset(player.mlb_id for player, stats, _ in bundles
                              if not is_active_player(player, stats, year)),
    )
    urls = [url for module in PAGES for url in module.build(site)]
    conn.close()

    write_sitemap(out_dir, [
        {"loc": absolute_url(url.path), "lastmod": url.lastmod.isoformat()} for url in urls
    ])
    write_robots(out_dir, absolute_url("sitemap.xml"))

    logger.info("Built %d player pages + index to %s", len(bundles), out_dir)
