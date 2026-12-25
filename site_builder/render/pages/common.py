"""各種頁面共用的資料與寫檔。"""

import datetime
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment


@dataclass(frozen=True)
class Site:
    """一次建置中所有頁面共用的資料，由 ``site.py`` 準備。

    ``bundles`` 是每位球員的 ``(player, stats, logs)``，依英文名排序；``role_stats`` 是
    ``{mlb_id: {角色: 成績列}}``，主要角色在前（``prepare_role_stats``）。

    兩者的內容會被就地修改：``prepare_role_stats`` 把 ``bundles`` 的成績列投影到主要角色；
    球員頁再由 ``build_role_data`` 補上衍生數據，``write_pitch_log_files`` 補上逐球紀錄的網址。
    """

    env: Environment
    out_dir: Path
    conn: sqlite3.Connection
    year: int
    built_at: datetime.datetime
    bundles: list[tuple]
    role_stats: dict[int, dict[str, list]]
    retired_ids: frozenset[int]


@dataclass(frozen=True)
class PageUrl:
    """``path`` 相對網站根目錄。"""

    path: str
    lastmod: datetime.date


def write_page(out_dir: Path, path: str, html: str) -> None:
    """寫成 ``<path>index.html``：GitHub Pages 與 http.server 都能用沒有副檔名的網址開啟。"""
    target = out_dir / path
    target.mkdir(parents=True, exist_ok=True)
    (target / "index.html").write_text(html, encoding="utf-8")
