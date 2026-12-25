"""表格、卡片與數據列要顯示哪些欄位。

桌機與手機各列自己的欄位（順序、分組不同，手機也有桌機沒有的欄位），引用同一批指標。
引用未定義的代號時 import 就會失敗，build 不會產生缺欄位的頁面。
"""

from dataclasses import dataclass
from functools import partial
from typing import ClassVar, Mapping, Optional, Sequence, Union

from ...positions import BATTER, PITCHER
from .metrics import METRICS
from .types import COUNT, MISSING, RATE3, TEXT, FieldType


@dataclass(frozen=True)
class Col:
    """引用指標並覆寫這張表需要的不同顯示方式。"""

    code: str
    type: Optional[FieldType] = None
    label: Optional[str] = None
    tip: Optional[str] = None
    formula: Optional[str] = None
    missing: str = MISSING
    key: Optional[str] = None
    unit: str = ""


@dataclass(frozen=True)
class Field:
    """指標套用覆寫後的結果，樣板只讀這個。"""

    code: str
    key: str
    label: str
    type: FieldType
    tip: Optional[str]
    formula: Optional[str]
    missing: str
    unit: str

    def text(self, values: Mapping) -> str:
        value = values.get(self.key)
        return self.missing if value is None or value == "" else self.type.format(value)


Ref = Union[str, Col]


def resolve(ref: Ref) -> Field:
    """代號或 ``Col`` → ``Field``；代號未定義時 ``KeyError``。"""
    col = ref if isinstance(ref, Col) else Col(ref)
    metric = METRICS[col.code]
    # 覆寫了說明就代表公式也不再適用，除非另外指定
    formula = col.formula if col.formula or col.tip else metric.formula
    return Field(
        code=col.code,
        key=col.key or col.code.rsplit(".", 1)[1],
        label=col.label or metric.label,
        type=col.type or metric.type,
        tip=col.tip or metric.tip,
        formula=formula,
        missing=col.missing,
        unit=col.unit,
    )


def fields(*refs: Ref) -> tuple[Field, ...]:
    return tuple(resolve(ref) for ref in refs)


@dataclass(frozen=True)
class Matrix:
    """手機：一列一項數據、一欄一筆資料（年度或球種）。適合項目多、筆數少的表格。

    ``main`` 排最前面；``detail`` 是其餘數據，一組或多組，每組以較亮的分隔線隔開。
    ``group_label`` 是同年多筆時欄頭的文字，``{}`` 代入筆數。
    """

    main: tuple[Field, ...]
    detail: tuple[tuple[Field, ...], ...]
    group_label: str = "{}隊"
    component: ClassVar[str] = "stat-matrix"


# 逐筆清單的欄寬。表頭與內容的字級不同，所以用 px 不用 ch
_CHAR_WIDTH = 9     # 內容字級（--text-body 15px）的一個等寬數字
_COLUMN_GAP = 13    # 與左邊一欄的距離


@dataclass(frozen=True)
class Rows:
    """手機：一列一筆資料，右側固定顯示 ``main``，點開才看 ``detail``。適合筆數多的表格。

    ``title`` 與 ``note`` 是左側的兩行識別資訊。
    """

    title: tuple[Field, ...]
    note: tuple[Field, ...]
    main: tuple[Field, ...]
    detail: tuple[Field, ...]
    component: ClassVar[str] = "stat-rows"

    def widths(self, rows: Sequence) -> list[int]:
        """``main`` 每一欄的寬度（px），由該欄最長的文字決定，省下的寬度留給左側的隊名。

        ``rows`` 是 ``views.rows.Row`` 的清單。
        """
        return [
            max(map(len, (f.label, *(f.text(row.values) for row in rows)))) * _CHAR_WIDTH + _COLUMN_GAP
            for f in self.main
        ]


@dataclass(frozen=True)
class Table:
    """``expandable`` 的表格第一欄是展開箭頭，年度列底下可帶各隊明細。"""

    name: str
    lead: tuple[Field, ...]
    desktop: tuple[Field, ...]
    mobile: Union[Matrix, Rows, None] = None
    expandable: bool = False

    @property
    def by_year(self) -> bool:
        """手機翻轉成一年一欄。其他的 ``Matrix`` 一筆資料一欄，例如一個球種。"""
        return isinstance(self.mobile, Matrix) and self.lead[0].code == "row.year"


_SEASON_LEAD = fields("row.year", "row.level", "row.team")
_YEAR_LEVEL = fields("row.year", "row.level")
# 比率在歷年進階數據以小數三位顯示，與其他表格的百分比不同
_STRIKE_RATE = Col("discipline.strike_pct", type=RATE3)
_CHASE = Col("discipline.o_swing_pct", label="Chase%", key="chase_pct")

_DISCIPLINE = ("zone_pct", "z_swing_pct", "o_swing_pct", "z_contact_pct", "swing_pct",
               "whiff_pct", "csw_pct", "swstr_pct")
_BATTED_BALL = ("gb_pct", "ld_pct", "fb_pct", "pu_pct", "air_pct", "pull_pct",
                "straight_pct", "oppo_pct")


def _scoped(scope: str, *names: str) -> tuple[str, ...]:
    return tuple(f"{scope}.{name}" for name in names)


_pitching = partial(_scoped, "pitching")
_batting = partial(_scoped, "batting")
_batted = partial(_scoped, "batted_ball")
_disc = partial(_scoped, "discipline")
_fielding = partial(_scoped, "fielding")

# Statcast 類表格同一年的多筆是不同層級，不是不同球隊
_LEVELS_LABEL = "{}層級"


def _discipline_matrix(*extra: str) -> Matrix:
    return Matrix(
        main=fields(*_disc("zone_pct", "whiff_pct", "csw_pct", "swstr_pct")),
        detail=(fields(*_disc(*extra, "z_swing_pct", "o_swing_pct", "z_contact_pct", "swing_pct",
                              "total_pitches")),),
        group_label=_LEVELS_LABEL,
    )


def _batted_ball_matrix(*extra: str) -> Matrix:
    return Matrix(
        main=fields(*_batted("gb_pct", "ld_pct", "fb_pct", "pu_pct")),
        detail=(fields(*_batted("air_pct", "pull_pct", "straight_pct", "oppo_pct", *extra, "bbe")),),
        group_label=_LEVELS_LABEL,
    )


def _game(code: str, key: str, tip: str, **overrides) -> Col:
    """比賽紀錄的單場欄位：key 是 gameLog 端點 ``stats[].splits[].stat`` 的欄位名；
    計數缺值顯示 0（API 省略沒發生的項目）。"""
    return Col(code, key=key, tip=tip, **{"missing": "0", **overrides})


_GAME_PITCHING = {
    "ip": _game("pitching.ip", "inningsPitched", "單場投球局數", type=COUNT,
                formula=r"\mathrm{\frac{Outs}{3}}", missing=MISSING),
    "h": _game("pitching.hits", "hits", "單場被安打數"),
    "r": _game("pitching.runs", "runs", "單場失分"),
    "er": _game("pitching.earned_runs", "earnedRuns", "單場自責分"),
    "bb": _game("pitching.bb", "baseOnBalls", "單場四壞球保送數"),
    "so": _game("pitching.so", "strikeOuts", "單場三振數"),
    "hr": _game("pitching.hr", "homeRuns", "單場被全壘打數"),
    "hb": _game("pitching.hbp", "hitByPitch", "單場觸身球數", label="HB"),
    "era": _game("pitching.era", "era", "累積防禦率", missing=MISSING,
                 formula=r"\mathrm{\frac{\sum ER\times 9}{\sum IP}}"),
    "result": Col("pitching.result"),
}
_GAME_BATTING = {
    "ab": _game("batting.ab", "atBats", "單場打數", formula=METRICS["batting.ab"].formula),
    "r": _game("batting.runs", "runs", "單場得分"),
    "h": _game("batting.hits", "hits", "單場安打數"),
    "2b": _game("batting.doubles", "doubles", "單場二壘安打數"),
    "3b": _game("batting.triples", "triples", "單場三壘安打數"),
    "hr": _game("batting.hr", "homeRuns", "單場全壘打數"),
    "rbi": _game("batting.rbi", "rbi", "單場打點數"),
    "bb": _game("batting.bb", "baseOnBalls", "單場四壞球保送數"),
    "k": _game("batting.so", "strikeOuts", "單場三振數", label="K"),
    "sb": _game("batting.sb", "stolenBases", "單場盜壘成功次數"),
    "cs": _game("batting.cs", "caughtStealing", "單場盜壘失敗次數"),
    "avg": _game("batting.avg", "avg", "累計打擊率", missing=MISSING),
    "ops": _game("batting.ops", "ops", "累計攻擊指數", missing=MISSING,
                 formula=METRICS["batting.ops"].formula),
}


_GAME_TITLE = fields("row.home_away", "row.opponent")


def _pick(group: dict, *names: str) -> tuple[Field, ...]:
    return fields(*(group[name] for name in names))


_VS_PITCH = (
    "pitch.count",
    *_disc("strike_pct", "zone_pct", "z_swing_pct", "o_swing_pct", "whiff_pct", "swstr_pct",
           "csw_pct", "put_away_pct"),
    *_batting("avg", "woba"),
    *_batted("barrel_pct", "hard_hit_pct"),
)
_VS_PITCH_MATRIX = Matrix(
    main=fields(*_batting("avg", "woba"), "discipline.whiff_pct", "batted_ball.hard_hit_pct"),
    detail=(fields(*_disc("strike_pct", "zone_pct", "z_swing_pct", "o_swing_pct", "swstr_pct",
                          "csw_pct", "put_away_pct"), "batted_ball.barrel_pct", "pitch.count"),),
)

_TABLES = (
    Table(
        "season_pitching", _SEASON_LEAD, expandable=True,
        desktop=fields(*_pitching("gp", "record", "gs", "sv", "hld", "ip", "bf", "hits",
                                  "earned_runs", "hr", "bb", "hbp", "so", "era")),
        mobile=Matrix(
            main=fields(*_pitching("era", "record", "ip", "so")),
            detail=(fields(*_pitching("gp", "gs", "bf", "sv", "hld")),
                    fields(*_pitching("hits", "earned_runs", "hr", "bb", "hbp"))),
        ),
    ),
    Table(
        "season_batting", _SEASON_LEAD, expandable=True,
        desktop=fields(*_batting("gp", "pa", "ab", "runs", "rbi", "hits", "doubles", "triples",
                                 "hr", "sb", "cs", "bb", "so", "avg", "obp", "slg", "ops")),
        mobile=Matrix(
            main=fields(*_batting("avg", "obp", "slg", "ops")),
            detail=(fields(*_batting("gp", "ab", "pa", "runs", "hits")),
                    fields(*_batting("doubles", "triples", "hr", "rbi", "bb")),
                    fields(*_batting("so", "hbp", "sb", "cs", "gdp"))),
        ),
    ),
    Table(
        "advanced_pitching", _SEASON_LEAD, expandable=True,
        desktop=fields(*_pitching("whip", "k_per_9", "bb_per_9", "h_per_9", "hr_per_9",
                                  "k_bb_ratio", "k_pct", "bb_pct"), _STRIKE_RATE,
                       *_pitching("avg", "obp", "slg", "ops", "babip", "go_ao", "pitches_per_pa")),
        mobile=Matrix(
            main=fields(*_pitching("whip", "k_per_9", "bb_per_9", "k_bb_ratio")),
            detail=(fields(*_pitching("h_per_9", "hr_per_9", "k_pct", "bb_pct"), _STRIKE_RATE,
                           *_pitching("avg", "obp", "slg", "ops", "babip", "go_ao",
                                      "pitches_per_pa")),),
        ),
    ),
    Table(
        "advanced_batting", _SEASON_LEAD, expandable=True,
        desktop=fields(*_batting("k_pct", "bb_pct", "iso", "babip", "xbh", "ab_per_hr", "go_ao",
                                 "sb_pct", "pitches_per_pa", "ibb", "hbp", "gdp", "gidpo",
                                 "sac_flies", "sac_bunts", "lob", "roe", "wo")),
        mobile=Matrix(
            main=fields(*_batting("k_pct", "bb_pct", "iso", "babip")),
            detail=(fields(*_batting("xbh", "ab_per_hr", "go_ao", "sb_pct", "pitches_per_pa",
                                     "ibb", "hbp", "gdp", "gidpo", "sac_flies", "sac_bunts",
                                     "lob", "roe", "wo")),),
        ),
    ),
    Table(
        "statcast_pitching", _YEAR_LEVEL,
        desktop=fields(*_pitching("fip", "xwpct"), Col("pitching.woba", key="woba_against"),
                       *_batted("xwoba", "barrel_pct", "hard_hit_pct", "avg_ev", "gb_pct",
                                "hr_fb_pct"), "discipline.whiff_pct", "pitching.avg_extension"),
        mobile=Matrix(
            main=fields("pitching.fip", Col("pitching.woba", key="woba_against"),
                        "batted_ball.xwoba", "pitching.xwpct"),
            detail=(fields(*_batted("barrel_pct", "hard_hit_pct", "avg_ev", "gb_pct", "hr_fb_pct"),
                           "discipline.whiff_pct", "pitching.avg_extension"),),
            group_label=_LEVELS_LABEL,
        ),
    ),
    Table(
        "statcast_batting", _YEAR_LEVEL,
        desktop=fields("batted_ball.bbe", "batting.woba", "batted_ball.xwoba",
                       *_batting("wrc_plus", "war"),
                       *_batted("barrel_pct", "hard_hit_pct", "avg_ev", "max_ev", "ev90",
                                "avg_la", "swsp_pct")),
        mobile=Matrix(
            main=fields("batting.woba", "batted_ball.xwoba", *_batting("wrc_plus", "war")),
            detail=(fields(*_batted("bbe", "barrel_pct", "hard_hit_pct", "avg_ev", "max_ev",
                                    "ev90", "avg_la", "swsp_pct")),),
            group_label=_LEVELS_LABEL,
        ),
    ),
    Table("discipline_pitching", _YEAR_LEVEL,
          desktop=fields(*_disc("total_pitches", *_DISCIPLINE)),
          mobile=_discipline_matrix()),
    Table("discipline_batting", _YEAR_LEVEL,
          desktop=fields(*_disc("total_pitches", "strike_pct", *_DISCIPLINE)),
          mobile=_discipline_matrix("strike_pct")),
    Table("batted_ball_pitching", _YEAR_LEVEL,
          desktop=fields(*_batted("bbe", *_BATTED_BALL)),
          mobile=_batted_ball_matrix()),
    Table("batted_ball_batting", _YEAR_LEVEL,
          desktop=fields(*_batted("bbe", *_BATTED_BALL, "pull_air_pct")),
          mobile=_batted_ball_matrix("pull_air_pct")),
    Table(
        "fielding", fields(Col("row.year", type=TEXT), "row.level", "row.team"),
        desktop=fields(*_fielding("position", "gp", "gs", "innings", "chances", "putouts",
                                  "assists", "errors", "fielding_pct", "dp", "tp",
                                  "range_factor_game", "range_factor_9", "throwing_errors")),
        # 一個守位一筆，資深球員超過 60 筆，所以用 Rows
        mobile=Rows(
            title=fields("row.year", "fielding.position"),
            note=fields("row.level", "row.team"),
            main=fields(*_fielding("fielding_pct", "innings", "errors", "dp")),
            detail=fields(*_fielding("gp", "gs", "chances", "putouts", "assists", "tp",
                                     "range_factor_game", "range_factor_9", "throwing_errors")),
        ),
    ),
    Table(
        "games_pitching", fields("row.date", "row.home_away", "row.opponent"),
        desktop=_pick(_GAME_PITCHING, "ip", "h", "r", "er", "bb", "so", "hr", "hb", "era", "result"),
        mobile=Rows(
            title=_GAME_TITLE,
            note=fields("row.date", "row.level", "pitching.result"),
            main=_pick(_GAME_PITCHING, "ip", "er", "so", "era"),
            detail=_pick(_GAME_PITCHING, "h", "r", "bb", "hr", "hb"),
        ),
    ),
    Table(
        "games_batting", fields("row.date", "row.home_away", "row.opponent"),
        desktop=_pick(_GAME_BATTING, "ab", "r", "h", "2b", "3b", "hr", "rbi", "bb", "k", "sb",
                      "cs", "avg", "ops"),
        mobile=Rows(
            title=_GAME_TITLE,
            note=fields("row.date", "row.level"),
            main=_pick(_GAME_BATTING, "ab", "h", "hr", "rbi"),
            detail=_pick(_GAME_BATTING, "r", "2b", "3b", "bb", "k", "sb", "cs", "avg", "ops"),
        ),
    ),
    Table(
        "pitch_arsenal", fields("pitch.type"),
        desktop=fields(*_scoped("pitch", "pct", "velo", "ivb", "hb", "spin", "extension", "v_rel",
                                "h_rel"), "discipline.zone_pct", _CHASE, "discipline.whiff_pct"),
        mobile=Matrix(
            main=fields(*_scoped("pitch", "pct", "velo", "spin", "ivb", "hb")),
            detail=(fields(*_scoped("pitch", "extension", "v_rel", "h_rel"),
                           "discipline.zone_pct", _CHASE, "discipline.whiff_pct"),),
        ),
    ),
    Table(
        "pitch_outcomes", fields("pitch.type"),
        desktop=fields("pitch.count", "pitch.pct",
                       *_disc("strike_pct", "z_whiff_pct", "o_swing_pct", "swstr_pct", "csw_pct",
                              "put_away_pct"),
                       *_pitching("avg", "woba"), *_batted("barrel_pct", "hard_hit_pct")),
        mobile=Matrix(
            main=fields(*_pitching("avg", "woba"), *_batted("barrel_pct", "hard_hit_pct")),
            detail=(fields(*_disc("strike_pct", "z_whiff_pct", "o_swing_pct", "swstr_pct",
                                  "csw_pct", "put_away_pct"), "pitch.count"),),
        ),
    ),
    Table("vs_pitch_type", fields("pitch.type"), desktop=fields(*_VS_PITCH), mobile=_VS_PITCH_MATRIX),
    Table("vs_pitch_group", fields(Col("pitch.group", key="type")), desktop=fields(*_VS_PITCH),
          mobile=_VS_PITCH_MATRIX),
)

TABLES: dict[str, Table] = {t.name: t for t in _TABLES}

# ── 一排「數值＋標籤」──
_K = Col("pitching.so", label="K")
HERO_STRIP = {
    PITCHER: fields("pitching.era", "pitching.whip", _K, *_pitching("record", "ip")),
    BATTER: fields(*_batting("avg", "ops", "hr", "rbi", "sb")),
}
CAREER_STRIP = {
    PITCHER: fields(*_pitching("gp", "era", "whip"), _K, *_pitching("record", "ip")),
    BATTER: fields(*_batting("gp", "avg", "ops", "hr", "rbi", "sb")),
}
CARD_STRIP = {
    PITCHER: fields(*_pitching("era", "whip"), _K, "pitching.record"),
    BATTER: fields(*_batting("avg", "hr", "ops", "sb")),
}

# ── 前端畫的欄位 ──
PITCH_LOG = fields(*_scoped(
    "pitch_log", "number", "balls_strikes", "inning", "pitch_type", "speed", "zone", "result",
    "ev", "la", "ivb", "hb", "spin", "extension", "pa_event", "video",
))

# key 對應 graph/season_trend.py 的 TrendMetric.key；順序即前端選單順序
_TREND_CONTACT = (
    "batted_ball.hard_hit_pct", "batted_ball.barrel_pct",
    Col("batted_ball.avg_ev", key="exit_velocity", unit=" mph"),
)
TREND = {
    PITCHER: fields(
        *_pitching("era", "avg", "k_pct", "bb_pct"),
        *_disc("whiff_pct", "csw_pct", "swstr_pct"), _CHASE, "discipline.z_contact_pct",
        *_TREND_CONTACT,
    ),
    BATTER: fields(
        *_batting("avg", "k_pct", "bb_pct", "woba"),
        Col("batted_ball.avg_ev", key="exit_velocity", unit=" mph"),
        *_batted("hard_hit_pct", "barrel_pct"),
        Col("batted_ball.swsp_pct", key="sweet_spot_pct"),
        "discipline.whiff_pct", _CHASE, *_disc("z_contact_pct", "swstr_pct"),
    ),
}


def client_field(field: Field) -> dict:
    """前端 JS 需要的欄位定義；省略空值以縮小頁面。"""
    data = {
        "key": field.key, "label": field.label, "tip": field.tip,
        "numeric": field.type.numeric, "decimals": field.type.decimals,
        "percent": field.type.percent, "unit": field.unit,
    }
    # 不能寫成 v not in (None, "", False)：0 == False，decimals=0 會被一起濾掉
    return {k: v for k, v in data.items() if v is not None and v is not False and v != ""}
