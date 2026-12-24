"""欄位型別：決定顯示格式、對齊與用哪個零件顯示。

捨入一律沿用 ``filters.floatformat`` / ``filters.pct_fmt``，不另寫一份。
"""

from dataclasses import dataclass
from functools import partial
from typing import Any, Callable, Optional

from ..filters import floatformat, num_dash, pct_fmt

# 缺值的顯示文字；個別欄位可用 Col(missing=...) 覆寫
MISSING = "-"


@dataclass(frozen=True)
class FieldType:
    """``decimals`` / ``percent`` 只給前端畫的欄位使用（逐球紀錄、走勢圖），
    ``None`` 表示原值直接顯示。"""

    name: str
    format: Callable[[Any], str]
    numeric: bool = True
    decimals: Optional[int] = None
    percent: bool = False


def _raw(value) -> str:
    return str(num_dash(value))


def _rate(digits: int) -> FieldType:
    return FieldType(f"rate{digits}", partial(floatformat, digits=digits), decimals=digits)


COUNT = FieldType("count", _raw)
RATE1 = _rate(1)
RATE2 = _rate(2)
RATE3 = _rate(3)
PERCENT = FieldType("percent", pct_fmt, decimals=1, percent=True)

TEXT = FieldType("text", _raw, numeric=False)
YEAR = FieldType("year", _raw, numeric=False)

# 以下用 tag 零件顯示，對應的樣式見 components/basic/tag
LEVEL = FieldType("level", _raw, numeric=False)
PITCH = FieldType("pitch", _raw, numeric=False)
HOME_AWAY = FieldType("home_away", _raw, numeric=False)
POSITION = FieldType("position", _raw, numeric=False)
RESULT = FieldType("result", _raw, numeric=False)

# 只出現在前端畫的逐球紀錄（components/composite/pitch-log）
PA_EVENT = FieldType("pa_event", _raw)
VIDEO = FieldType("video", _raw)
