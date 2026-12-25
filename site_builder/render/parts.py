"""依登記表（``tabs.py``）輸出區塊：主頁內的外框與 ``<template>``，以及逐年內容檔。

區塊的內容從哪裡來只在這裡決定；前端由 ``components/shell/block/block.js`` 依外框裡的資訊取得，
不自行組路徑。
"""

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from jinja2 import Environment
from markupsafe import Markup

from ..util.json import dumps_json
from .assets import DEVICE_QUERIES, content_version
from .fields.tables import CAREER_STRIP, TABLES, client_field
from .tabs import CHARTS, Block, ByRole, Filter, Split, Tab
from .urls import part_path
from .views.blocks import YearPart
from .views.role_data import RoleData
from .views.rows import year_columns

DEVICES = tuple(DEVICE_QUERIES)


def _for_role(value, role: str):
    return value[role] if isinstance(value, dict) else value


def _compact(html: str) -> Markup:
    """去掉樣板的換行與縮排。屬性值裡的換行由 tooltip.desktop.j2 寫成 ``&#10;``，不受影響。"""
    return Markup(re.sub(r"\s*\n\s*", "", html))


@dataclass(frozen=True)
class PartRenderer:
    """把一位擁有者（球員）的區塊渲染出來並寫入逐年檔案。

    ``template_dir`` 是區塊樣板 ``<key>.j2`` 所在的資料夾，其他頁面可以用自己的。
    """

    env: Environment
    out_dir: Path
    owner: Any
    template_dir: str = "pages/player/blocks"

    # ── 內容 ──

    def _exists(self, name: str) -> bool:
        return (self.env.loader is not None
                and f"{self.template_dir}/{name}" in _template_names(self.env))

    def _render(self, name: str, data, role: str) -> Markup:
        template = self.env.get_template(f"{self.template_dir}/{name}")
        return Markup(template.render(
            data=data, role=role, tables=TABLES, career_strip=CAREER_STRIP,
        ))

    def layouts(self, block: Block) -> tuple[str, ...]:
        """區塊的版面：``("shared",)`` 或 ``DEVICES``。登記不合法時丟 ``ValueError``。"""
        custom = [d for d in DEVICES if self._exists(f"{block.key}.{d}.j2")]
        # table 可以只用專屬樣板取代其中一種裝置，兩者算同一種來源
        sources = [bool(block.charts), self._exists(f"{block.key}.j2"),
                   bool(block.table or custom)]
        if sum(sources) != 1:
            raise ValueError(f"區塊 {block.key} 必須剛好有一種內容來源（charts／table／樣板）")
        if custom and not block.table and len(custom) != len(DEVICES):
            raise ValueError(f"區塊 {block.key} 只有 {custom[0]} 樣板，缺另一種裝置")
        return DEVICES if block.table or custom else ("shared",)

    def _content(self, block: Block, layout: str, data, role: str) -> Markup:
        if block.table and not self._exists(f"{block.key}.{layout}.j2"):
            spec = TABLES[_for_role(block.table, role)]
            name = "stat-table" if layout == "desktop" else spec.mobile.component
            module = self.env.get_template(f"components/stats/{name}/{name}.{layout}.j2").module
            rows = year_columns(data) if layout == "mobile" and spec.by_year else data
            return _compact(module.render(spec, rows))
        if layout == "shared":
            return self._render(f"{block.key}.j2", data, role)
        return _compact(self._render(f"{block.key}.{layout}.j2", data, role))

    def _write(self, block: Block, role: str, year: int, suffix: str, content: str) -> str:
        """寫入一個逐年檔案，回傳帶版本的網址。版本由內容算出，沒變的檔案可沿用快取。"""
        path = part_path(self.owner, role, block.key, year, suffix)
        target = self.out_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        version = content_version(content.encode("utf-8"))
        return f"{self.env.globals['page_url'](path)}?v={version}"

    def _source(self, block: Block, role: str, year: int, part: YearPart) -> dict:
        """一個年份的層級選項與各版面網址，前端讀的格式見 ``components/shell/block/block.js``。"""
        source: dict[str, Any] = {"levels": part.levels}
        if part.levels_by_stat:
            source["levelsByStat"] = part.levels_by_stat
        if block.charts:
            source["data"] = self._write(block, role, year, "json", dumps_json(part.data))
            return source
        for layout in self.layouts(block):
            suffix = "html" if layout == "shared" else f"{layout}.html"
            html = self._content(block, layout, part.data, role)
            source[layout] = self._write(block, role, year, suffix, html)
        return source

    # ── 外框 ──

    def _filters(self, block: Block, role: str, years: dict[int, YearPart]) -> list[dict]:
        """篩選列；選項先給最新一年的，換年份時由前端依 ``sources`` 更新層級。"""
        latest = next(iter(years.values()))
        stats, levels = _for_role(block.stats, role), latest.levels
        if stats:
            levels = latest.levels_by_stat.get(stats[0].key, levels)
        bars = {
            Filter.STAT: ("數據", [(f.key, f.label) for f in stats or ()]),
            Filter.LEVEL: ("層級", levels),
            Filter.SIDE: _for_role(block.sides, role),
        }
        listed = [(f.value, *bars[f]) for f in block.filters]
        # 年度排在數據之後、層級之前
        at = 1 if Filter.STAT in block.filters else 0
        listed.insert(at, ("year", "年度", [(year, year) for year in years]))
        return [{"name": n, "label": label, "options": options} for n, label, options in listed]

    def block(self, block: Block, data: RoleData) -> Optional[Markup]:
        """區塊外框的 HTML；沒有資料又沒有設定空狀態文字時回傳 ``None``，不輸出。"""
        view = block.view(data)
        if view is None and block.empty is None:
            return None
        context: dict[str, Any] = {
            "block": block,
            "title": _for_role(block.title, data.role),
            "role": data.role if block.per_role else None,
            "count": len(view) if block.counted and view else None,
            "filters": [], "templates": {}, "config": None, "content": None,
            "charts": [CHARTS[name] for name in block.charts],
        }
        if view is None:
            context["charts"] = []
        elif block.split is Split.YEAR:
            context["filters"] = self._filters(block, data.role, view)
            context["config"] = {
                "years": {y: self._source(block, data.role, y, part) for y, part in view.items()}
            }
            if block.stats:
                context["config"]["stats"] = [client_field(f) for f in block.stats[data.role]]
        elif self.layouts(block) == ("shared",):
            context["content"] = self._content(block, "shared", view, data.role)
        else:
            context["templates"] = {
                layout: self._content(block, layout, view, data.role) for layout in DEVICES
            }
        template = self.env.get_template("components/shell/block/block.j2")
        return Markup(template.render(**context))


def _template_names(env: Environment) -> frozenset[str]:
    """樣板清單；一次 build 會查上萬次，存在 env 上避免重複掃描資料夾。"""
    names = getattr(env, "_part_template_names", None)
    if names is None:
        names = frozenset(env.list_templates())
        env._part_template_names = names
    return names


@dataclass(frozen=True)
class Panel:
    """一個分頁的內容：依序的區塊 HTML，以及沒有任何區塊的角色。"""

    tab: Tab
    blocks: list[Markup]
    empty_roles: list[str] = field(default_factory=list)


def render_panels(renderer: PartRenderer, roles: list[RoleData],
                  tabs: tuple[Tab, ...]) -> list[Panel]:
    """``tabs`` 的所有分頁；``roles[0]`` 是主要角色，兩個角色共用的區塊以它的資料輸出。"""
    panels = []
    for tab in tabs:
        blocks, shown = [], set()
        for block in tab.blocks:
            for data in roles if block.per_role else roles[:1]:
                html = renderer.block(block, data)
                if html is not None:
                    blocks.append(html)
                    shown.update([data.role] if block.per_role else [d.role for d in roles])
        missing = [d.role for d in roles if d.role not in shown]
        panels.append(Panel(tab, blocks, missing if tab.empty else []))
    return panels


def validate_tabs(renderer: PartRenderer, tabs: tuple[Tab, ...]) -> None:
    """檢查登記表；不合法時 build 直接失敗，而不是產生缺內容的頁面。"""
    blocks = [block for tab in tabs for block in tab.blocks]
    for kind, keys in (("分頁", [t.key for t in tabs]), ("區塊", [b.key for b in blocks])):
        repeated = [key for key, count in Counter(keys).items() if count > 1]
        if repeated:
            raise ValueError(f"{kind} key 重複：{repeated}")
    files = _template_names(renderer.env)
    needed = [f"components/shell/tabs/icons/{tab.key}.svg" for tab in tabs]
    needed += [f"components/stats/charts/{c}.js" for b in blocks for c in b.charts]
    missing = [name for name in needed if name not in files]
    if missing:
        raise ValueError(f"缺少分頁 icon 或圖表模組：{missing}")
    for block in blocks:
        renderer.layouts(block)
        tables: ByRole = block.table if isinstance(block.table, dict) else {"": block.table or ""}
        unknown = [t for t in tables.values() if t and t not in TABLES]
        unknown += [c for c in block.charts if c not in CHARTS]
        if unknown:
            raise ValueError(f"區塊 {block.key} 引用未登記的表格或圖表：{unknown}")
        for kind, options in ((Filter.STAT, block.stats), (Filter.SIDE, block.sides)):
            if (kind in block.filters) != bool(options):
                raise ValueError(f"區塊 {block.key} 的 Filter.{kind.name} 與它的選項必須一起登記")
        if block.filters and block.split is not Split.YEAR:
            raise ValueError(f"區塊 {block.key} 有篩選但沒有逐年內容")
        if block.charts and block.split is not Split.YEAR:
            raise ValueError(f"區塊 {block.key} 的圖表必須逐年輸出")
