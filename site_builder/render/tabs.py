"""分頁與區塊的登記表：「哪裡放什麼、從哪裡載入」的唯一來源。

build 依它產生 HTML 與片段檔（``parts.py``），前端依同一份結果載入
（``components/shell/block``），並在閒置時預載每個逐年區塊的最新一年。
"""

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional, Union

from ..positions import BATTER, PITCHER
from .fields.tables import TREND, Field
from .views import blocks as view


class Split(Enum):
    NONE = "none"   # 內容隨主頁
    YEAR = "year"   # 每年一檔，點到或預載時才抓（只預載最新一年）


class Filter(Enum):
    """年份以外的篩選（``split=YEAR`` 的區塊一定有年份選單）。"""

    STAT = "stat"       # 選項由 Block.stats 登記
    LEVEL = "level"     # 選項由每年的內容決定
    SIDE = "side"       # 選項由 Block.sides 登記


ByRole = dict[str, str]     # {PITCHER: ..., BATTER: ...}


@dataclass(frozen=True)
class Block:
    key: str                                    # 樣板檔名、片段檔名，不可重複
    title: Union[str, ByRole, None]             # 依角色不同時用 ByRole
    view: Callable                              # 收 RoleData；沒有資料時回傳 None
    table: Union[str, ByRole, None] = None      # 直接套用表格零件，不需要樣板
    charts: tuple[str, ...] = ()                # CHARTS 的 key；輸出 JSON，由 charts 零件畫
    split: Split = Split.NONE
    filters: tuple[Filter, ...] = ()
    stats: Optional[dict[str, tuple[Field, ...]]] = None    # {角色: 可以選的數據}
    sides: Optional[dict[str, tuple[str, view.Options]]] = None     # {角色: (選單名稱, 選項)}
    per_role: bool = True                       # False：兩個角色共用一份
    empty: Optional[str] = None                 # 沒資料時的文字；None 代表整個區塊不輸出
    counted: bool = False                       # 標題後面顯示筆數
    frame: str = ""                             # 外框變體（section.css 的 section--*），空白分隔；
                                                # 只管外觀，位置寫在 styles/layout/


@dataclass(frozen=True)
class Chart:
    """一張圖的外框。畫法在 ``components/stats/charts/<key>.js``。"""

    key: str
    empty: str
    title: Optional[str] = None     # None：區塊標題已經說明，不另外顯示
    half: bool = False              # 桌機佔半欄


@dataclass(frozen=True)
class Tab:
    key: str                        # 網址 ?tab= 的值，也是 components/shell/tabs/icons/<key>.svg
    title: str
    blocks: tuple[Block, ...]
    empty: Optional[str] = None     # 分頁內沒有任何區塊輸出時的文字


CHARTS = {
    chart.key: chart
    for chart in (
        Chart("trend", empty="沒有可用的數據"),
        Chart("usage", title="對左右打球種使用率", empty="尚無左右打配球資料", half=True),
        Chart("movement", title="球種位移", empty="尚無投球位移資料", half=True),
        Chart("plinko", title="球種逐球數分布圖", empty="尚無逐球數資料"),
    )
}

PLAYER_TABS = (
    Tab("bio", "球員資料", blocks=(
        Block("profile", "個人資料", view.profile, per_role=False, frame="card"),
        Block("next_game", "下場比賽", view.next_game, per_role=False, frame="card",
              empty="近期尚無可用賽程資料"),
        Block("transactions", "異動紀錄", view.transactions, per_role=False, counted=True,
              frame="card tinted"),
        Block("career", "生涯與本季數據", view.career, frame="card title-on-mobile"),
    )),
    Tab("stats", "基礎數據", blocks=(
        Block("season_stats", "歷年賽季成績", view.seasons, empty="尚無數據",
              table={PITCHER: "season_pitching", BATTER: "season_batting"}),
    )),
    Tab("gamelogs", "比賽紀錄", blocks=(
        Block("gamelogs", "比賽紀錄", view.game_logs, split=Split.YEAR, filters=(Filter.LEVEL,),
              empty="尚無出賽紀錄"),
    )),
    Tab("advanced", "進階數據", blocks=(
        Block("season_advanced", "歷年進階數據", view.seasons, empty="尚無數據",
              table={PITCHER: "advanced_pitching", BATTER: "advanced_batting"}),
        Block("statcast", "Statcast 概覽", view.statcast, empty="尚無 Statcast 數據",
              table={PITCHER: "statcast_pitching", BATTER: "statcast_batting"}),
        Block("discipline", "Plate Discipline", view.statcast,
              table={PITCHER: "discipline_pitching", BATTER: "discipline_batting"}),
        Block("batted_ball", "擊球型態", view.batted_ball,
              table={PITCHER: "batted_ball_pitching", BATTER: "batted_ball_batting"}),
        Block("arsenal", {PITCHER: "投球球種分析", BATTER: "對戰球種分析"}, view.arsenal,
              split=Split.YEAR, filters=(Filter.LEVEL, Filter.SIDE), sides=view.SIDE_FILTER),
    )),
    Tab("fielding", "守備數據", blocks=(
        Block("fielding", "歷年守備數據", view.fielding, table="fielding", empty="尚無守備數據"),
    )),
    Tab("plot", "數據圖表", empty="尚無本賽季數據圖表", blocks=(
        Block("season_trend", "賽季走勢圖", view.season_trend, charts=("trend",),
              split=Split.YEAR, filters=(Filter.STAT, Filter.LEVEL), stats=TREND,
              frame="chart"),
        Block("pitch_charts", None, view.pitch_charts, charts=("usage", "movement", "plinko"),
              split=Split.YEAR, filters=(Filter.LEVEL,), frame="chart"),
    )),
)

# 每種頁面的分頁，也是 build 檢查的範圍；區塊的專屬樣板放在 pages/<頁>/blocks/
PAGE_TABS = {"player": PLAYER_TABS}
