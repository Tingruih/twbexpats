"""球員頁各區塊的 view：從 ``RoleData`` 挑資料，交給 ``rows`` 等函式整理。

沒有資料時一律回傳 ``None``，由登記表（``render/tabs.py``）決定顯示文字或不輸出。
"""

from dataclasses import dataclass, field
from typing import Any, Optional

from ...constants import BAT_SIDE_SPLITS, PITCH_HAND_SPLITS
from ...levels import ALL_LEVELS, level_display, level_label
from ...positions import BATTER, PITCHER
from ...util.units import height_to_cm, lbs_to_kg
from .role_data import RoleData
from .rows import (
    fielding_rows,
    game_rows,
    pitch_legend,
    plain_rows,
    season_rows,
    statcast_rows,
    with_record,
)

Options = list[tuple[str, str]]     # 選單選項：[(值, 顯示文字)]


@dataclass(frozen=True)
class YearPart:
    """每年一檔的區塊其中一年的內容，以及該年的層級選項。

    ``levels_by_stat``：某些數據只在部分層級有資料時，該數據自己的層級選項。
    """

    data: Any
    levels: Options
    levels_by_stat: dict[str, Options] = field(default_factory=dict)


# ── 球員資料 ──

def profile(d: RoleData) -> dict:
    p = d.player
    height_cm, weight_kg = height_to_cm(p.height), lbs_to_kg(p.weight)
    facts = [
        ("出生日期", p.birth_date and f"{p.birth_date}{f' ({p.age}歲)' if p.age else ''}"),
        ("出生地", ", ".join(part for part in (p.birth_city, p.birth_country) if part)),
        ("身高", p.height and f"{p.height}{f' ({height_cm} cm)' if height_cm else ''}"),
        ("體重", p.weight and f"{p.weight} lbs{f' ({weight_kg} kg)' if weight_kg else ''}"),
        ("打擊方向", p.bat_side),
        ("投球手", p.pitch_hand),
    ]
    return {
        "facts": [(label, value) for label, value in facts if value],
        "status": {"category": p.status_category, "text": p.status_display},
    }


def next_game(d: RoleData) -> Optional[dict]:
    if not d.next_game:
        return None     # 已結束或查不到賽程
    return {
        "side": "vs" if d.next_game.get("is_home") else "@",
        "opponent": d.next_game.get("opponent"),
        "time": d.next_game.get("game_time"),
        "venue": d.next_game.get("venue"),
    }


def transactions(d: RoleData) -> Optional[list]:
    return d.player.transactions_json or None   # 沒有任何異動紀錄


def career(d: RoleData) -> Optional[list]:
    """生涯累計與本季合計，各為一組「標題＋數據列」。"""
    groups = []
    if d.career:
        groups.append((f"生涯累計 ({d.career['years_range']})", d.career))
    if d.season:
        groups.append((f"{d.season['year']} 賽季 — {d.season['teams_display']}", d.season))
    return [
        # 局數 0 代表沒有投球資料，與缺值同樣顯示 -
        {"title": title, "values": {**with_record(stat), "ip": stat.get("ip") or None}}
        for title, stat in groups
    ] or None       # 沒有任何成績


# ── 歷年表格 ──

def seasons(d: RoleData) -> Optional[list]:
    return season_rows(d.year_groups, d.current_year) or None      # 沒有成績列


def statcast(d: RoleData) -> Optional[list]:
    return statcast_rows(d.statcast_by_year, d.current_year) or None    # 沒有 Statcast


def batted_ball(d: RoleData) -> Optional[list]:
    # 沒有 Statcast，或沒有任何擊球事件
    return statcast_rows(d.statcast_by_year, d.current_year, need="bbe") or None


def fielding(d: RoleData) -> Optional[list]:
    return fielding_rows(d.fielding, d.current_year) or None       # 沒有守備紀錄


# ── 每年一檔 ──

def game_logs(d: RoleData) -> Optional[dict[int, YearPart]]:
    parts = {}
    for year, logs in d.logs_by_year.items():
        rows = game_rows(logs, year, d.role)
        # 選項依出現順序（最近的比賽在前）；層級未知（空字串）的比賽只在全部時顯示
        names = list(dict.fromkeys(r.values["level"] for r in rows if r.values["level"]))
        levels = [(name, name) for name in names]
        if len(names) > 1:
            levels.insert(0, (ALL_LEVELS, level_label(ALL_LEVELS, year)))
        parts[year] = YearPart(rows, levels)
    return parts or None    # 沒有任何出賽


def _entry_levels(entries: list, year: int) -> Options:
    return [(level_display(e["sport_level"], year), level_label(e["sport_level"], year))
            for e in entries]


def _usage(usage: Optional[dict]) -> Optional[dict]:
    """各球數配球比例：``types`` 為球種，``counts`` 為各球數情境與每個球種的比例。"""
    types, rows = (usage or {}).get("pitch_types"), (usage or {}).get("rows")
    if not types or not rows:
        return None     # 該分組沒有投球
    counts = []
    for row in rows:
        if row["key"] == "all":
            continue
        shares = {pt["type"]: pt["pct"] for pt in row["pitch_types"]}
        counts.append({"label": row["label"], "counts": row["counts_label"], "shares": shares})
    return {"types": types, "counts": counts}


def _pitcher_side(split: dict) -> Optional[dict]:
    pitches, outcomes = split.get("pitch_arsenal") or [], split.get("pitch_outcomes") or []
    usage = _usage(split.get("pitch_usage_by_count"))
    if not (pitches or outcomes or usage):
        return None     # 沒有對上這一側的打者
    return {
        "pitches": plain_rows(pitches),
        "outcomes": plain_rows(outcomes),
        "usage": usage,
        # 各表第一欄（球種）的中英對照，只列該表出現過的球種
        "legends": {
            "pitches": pitch_legend(pitches),
            "outcomes": pitch_legend(outcomes),
            "usage": pitch_legend(usage and usage["types"]),
        },
    }


def _batter_side(split: dict) -> Optional[dict]:
    types, groups = split.get("vs_pitch_types") or [], split.get("vs_pitch_groups") or []
    usage = _usage(split.get("pitch_group_usage_by_count"))
    if not (types or groups or usage):
        return None     # 沒有對上這一側的投手
    return {
        "types": plain_rows(types),
        "groups": plain_rows(groups),
        "usage": usage,
        # 分類表與配球比例的第一欄是三大類，說明已寫在 pitch.group 欄位，不需要對照表
        "legends": {"types": pitch_legend(types)},
    }


# 對戰左右側的選單：投手看打者的打擊側，打者看投手的慣用手。
# 選項直接用 stats/tables 切分項數據的同一張表，選單的值才會對得上 splits 的 key
SIDE_FILTER = {
    PITCHER: ("對戰打者", BAT_SIDE_SPLITS),
    BATTER: ("對戰投手", PITCH_HAND_SPLITS),
}


def arsenal(d: RoleData) -> Optional[dict[int, YearPart]]:
    """球種分析：每個層級、每個對戰左右側一組。"""
    pitcher = d.role == PITCHER
    split_key = "pitcher_bat_side_splits" if pitcher else "batter_pitch_hand_splits"
    build_side = _pitcher_side if pitcher else _batter_side
    side_keys = [value for value, _ in SIDE_FILTER[d.role][1]]

    parts = {}
    for year, entries in d.statcast_by_year.items():
        levels = _entry_levels(entries, year)
        sections = []
        for (level, _), entry in zip(levels, entries):
            splits = entry["sc"].get(split_key) or {}
            # 舊資料沒有左右分組時，「全部」退回頂層的同名欄位
            sides = [(side, build_side(splits.get(side) or (entry["sc"] if side == "all" else {})))
                     for side in side_keys]
            sections.append({"level": level, "sides": sides})
        parts[year] = YearPart(sections, levels)
    return parts or None    # 沒有 Statcast


# ── 圖表 ──

def pitch_charts(d: RoleData) -> Optional[dict[int, YearPart]]:
    """各層級的圖表資料。值為 None 代表有這張圖但沒有資料；打者沒有的圖不放鍵。"""
    parts = {}
    for year, entries in d.statcast_by_year.items():
        levels = _entry_levels(entries, year)
        data = {}
        for (level, _), entry in zip(levels, entries):
            sc = entry["sc"]
            charts = {"plinko": _if_any(sc.get("pitch_plinko"), "total_pitches")}
            if d.role == PITCHER:
                charts["usage"] = _usage_by_side(sc.get("pitcher_bat_side_splits"))
                charts["movement"] = _if_any(sc.get("pitch_movement"), "points")
            data[level] = charts
        parts[year] = YearPart(data, levels)
    return parts or None    # 沒有 Statcast


def _if_any(chart: Optional[dict], key: str) -> Optional[dict]:
    """``key`` 為空或 0 的圖表資料等於沒有任何一球，回傳 None 顯示空狀態。"""
    return chart if chart and chart.get(key) else None


def _usage_by_side(splits: Optional[dict]) -> Optional[dict]:
    """對左右打球種使用率圖只需要球種、球數與比例，其餘球種數據不輸出。"""
    sides = {
        side: [{k: pt[k] for k in ("type", "count", "pct")}
               for pt in ((splits or {}).get(side) or {}).get("pitch_arsenal") or []]
        for side in ("L", "R")
    }
    return sides if any(sides.values()) else None   # 沒有左右打分組


def season_trend(d: RoleData) -> Optional[dict[int, YearPart]]:
    parts = {year: _trend_part(levels) for year, levels in d.trend_by_year.items()}
    return parts or None    # 沒有例行賽紀錄


def _trend_part(levels: dict) -> YearPart:
    """一年的走勢圖。

    某項數據只在部分層級有資料時（例如 AA 沒有投球追蹤），該數據的層級選單只列有資料
    的層級，「全部層級」的曲線也只畫這些層級的比賽。
    """
    real = [key for key in levels if key != ALL_LEVELS]
    stats = [key for key in levels[real[0]]["games"][0] if key not in ("date", "date_key")]
    available = {
        stat: [key for key in real if any(g[stat] is not None for g in levels[key]["games"])]
        for stat in stats
    }

    def options(keys: list) -> Options:
        choices = [(key, levels[key]["level_label"]) for key in keys]
        if len(keys) > 1:
            label = (levels[ALL_LEVELS]["level_label"] if keys == real
                     else " + ".join(text for _, text in choices))
            choices.insert(0, (ALL_LEVELS, label))
        return choices

    data = {key: {"trend": levels[key]["games"]} for key in real}
    if ALL_LEVELS in levels:
        data[ALL_LEVELS] = {"trend": [
            {k: None if k in available and game["level_label"] not in available[k] else v
             for k, v in game.items()}
            for game in levels[ALL_LEVELS]["games"]
        ]}
    return YearPart(data, options(real), {
        stat: options(keys) for stat, keys in available.items() if keys != real
    })
