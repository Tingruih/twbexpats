"""表格與卡片的列：把 DB 列整理成扁平的 ``values``，並決定列的類型與順序。

這裡的函式只收資料列或逐場紀錄，不收球員或頁面，其他頁面可以直接重複使用。
"""

from dataclasses import dataclass, field, replace
from itertools import groupby
from typing import Mapping, Optional

from ...constants import PITCH_TYPE_ZH
from ...levels import COMBINED_LEVEL, level_display
from ...positions import PITCHER
from ..filters import num_dash

NORMAL = "normal"    # 一般資料列
SEASON = "season"    # 年度列；同年多隊時為合計，並帶有 DETAIL 子列
DETAIL = "detail"    # 年度下的單隊明細
TOTAL = "total"      # 跨層級合計列，排在該年度最後


@dataclass(frozen=True)
class Row:
    """``values`` 的 key 對應 ``fields.tables.Field.key``。"""

    kind: str
    values: Mapping
    current: bool = False                    # 當季，桌機以底色標示
    details: tuple["Row", ...] = field(default=())

    @property
    def is_total(self) -> bool:
        """層級欄顯示「合計」而不是單一層級。"""
        return self.kind == TOTAL or bool(self.details)


def with_record(stat: Mapping) -> dict:
    """附上 ``W-L`` 組合字串的成績列；任一邊缺值時該邊顯示 ``-``。"""
    record = f"{num_dash(stat.get('wins'))}-{num_dash(stat.get('losses'))}"
    return {**stat, "record": record}


def _team_values(stat) -> dict:
    return {
        **with_record(stat),
        "level": level_display(stat.sport_level, stat.year),
        "team": stat.team_name,
    }


def season_rows(year_groups: list, current_year: int) -> list[Row]:
    """歷年成績（``compute_year_groups`` 的輸出）：一年一列，同年多隊時附各隊明細。"""
    rows = []
    for group in year_groups:
        summary = with_record(group["summary"])
        details: tuple[Row, ...] = ()
        if group["multi"]:
            details = tuple(Row(DETAIL, _team_values(s)) for s in group["rows"])
        else:
            only = _team_values(group["rows"][0])
            summary.update(level=only["level"], team=only["team"])
        rows.append(Row(SEASON, summary, group["year"] == current_year, details))
    return rows


def _statcast_values(entry: dict, year: int) -> dict:
    """一個層級（或合計）的 Statcast 與需要聯盟常數的數據，攤平成一層。"""
    stat = entry["stat"] or {}   # 跨層級合計沒有對應的成績列
    wrc_plus = stat.get("wrc_plus")
    return {
        **entry["sc"],
        "year": year,
        "level": level_display(entry["sport_level"], year),
        "fip": stat.get("fip"),
        "xwpct": stat.get("xwpct"),
        "war": stat.get("war"),
        # expectedStatistics 沒有打席時回 0，視為沒有資料
        "xwoba": (stat.get("expected") or {}).get("xwoba") or None,
        # MLB 優先用 API 的 wRC+，沒有時用自算值（annotate_wrc_plus）
        "wrc_plus": stat.get("wrc_plus_calc") if wrc_plus is None else wrc_plus,
    }


def statcast_rows(by_year: dict, current_year: int, need: Optional[str] = None) -> list[Row]:
    """逐年逐層級的 Statcast 列（``build_statcast_entries`` 的輸出），合計排在該年度最後。

    ``need``：該欄位明確為 None 的列不列出（例如沒有任何擊球事件的層級）。
    欄位不存在是另一回事——只有自算 wRC+、沒有 Statcast 的層級仍要列出。
    """
    rows = []
    for year, entries in by_year.items():
        ordered = sorted(entries, key=lambda e: e["sport_level"] == COMBINED_LEVEL)
        for entry in ordered:
            if need and entry["sc"].get(need, "") is None:
                continue
            kind = TOTAL if entry["sport_level"] == COMBINED_LEVEL else NORMAL
            rows.append(Row(kind, _statcast_values(entry, year), year == current_year))
    return rows


def fielding_rows(entries: list, current_year: int) -> list[Row]:
    """守備列，一個守位一列。"""
    return [
        Row(NORMAL, {
            **entry,
            "level": level_display(entry["sport_level"], entry["year"]),
            "team": entry["team_name"],
        }, entry["year"] == current_year)
        for entry in entries
    ]


# gameLog 端點 stat 物件的結果欄位 → 顯示代號，依此順序取第一個成立的
_RESULTS = (("wins", "W"), ("losses", "L"), ("saves", "S"), ("holds", "H"))


def game_rows(logs: list, year: int, role: str) -> list[Row]:
    """逐場紀錄。``pitch_log_url`` 為空字串代表該場沒有逐球資料。"""
    rows = []
    for log in logs:
        values = {
            **log.stats_json,
            "date": log.date,
            "home_away": log.is_home,
            "opponent": log.opponent,
            "level": level_display(log.sport_level, year),
            "pitch_log_url": log.pitch_data_url,
        }
        if role == PITCHER:
            # 沒有任何勝敗救援中繼時為 None，顯示 -
            values["result"] = next((code for key, code in _RESULTS if values.get(key)), None)
        rows.append(Row(NORMAL, values))
    return rows


def plain_rows(entries: Optional[list]) -> list[Row]:
    """已經是扁平 dict 的列（球種表格）。"""
    return [Row(NORMAL, entry) for entry in entries or []]


def pitch_legend(entries: Optional[list]) -> Optional[list[tuple[str, str]]]:
    """球種欄表頭說明的中英對照：``[(英文名, 中文), ...]``。

    只列出該表實際出現過的球種，順序沿用資料列既有的球數降冪，與逐球紀錄 Result 欄的
    對照表慣例一致。查不到中文的代碼（IN/PO/AB/AS/NP 等非球種事件）略過。
    """
    pairs: dict[str, str] = {}
    for entry in entries or []:
        code = str(entry.get("type") or "").upper()
        zh = PITCH_TYPE_ZH.get(code)
        if zh:
            # CU 與 CB 的英文名都是 Curveball，同名只留第一個
            pairs.setdefault(entry.get("name") or code, zh)
    return list(pairs.items()) or None      # 沒有任何可對照的球種，表頭不附對照表


def year_columns(rows: list[Row]) -> list[Row]:
    """手機翻轉表（``Table.by_year``）的欄：由舊到新，一年一欄。

    同年有跨層級合計時以合計代表該年，各層級成為它的明細；沒有合計就各自一欄。
    明細也一併反轉，表頭由左到右才會是「各隊、合計」依序接在一起。
    """
    columns: list[Row] = []
    for _, group in groupby(rows, key=lambda row: row.values["year"]):
        year = list(group)
        total = next((row for row in year if row.kind == TOTAL), None)
        if total:
            levels = tuple(row for row in year if row is not total)
            year = [replace(total, details=levels)]
        columns.extend(replace(row, details=row.details[::-1]) for row in year)
    return columns[::-1]
