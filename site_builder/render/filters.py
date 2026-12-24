"""Custom Jinja2 filters."""

import json
from decimal import Decimal

from jinja2 import Undefined
from markupsafe import Markup

from ..util.numbers import round_half_up, safe_float


def floatformat(value, digits=2):
    """Format a numeric value with fixed decimal places (half-up), or '-' for None.

    顯示值可能已被 API 捨入過一次（例如 K/9 給兩位、這裡顯示一位）；用
    round_half_up 至少讓 9.45 顯示成 9.5，而不是 f-string 依二進位值給的 9.4。
    """
    # 樣板取不存在的 key（例如投手頁混入的打擊逐場紀錄沒有 era）
    if isinstance(value, Undefined):
        return "-"
    number = safe_float(value)
    # 缺值或無法解析（例如 API 的 "-.--"、".---"）
    if number is None:
        return "-"
    digits = int(digits)
    return f"{round_half_up(number, digits):.{digits}f}"


def num_dash(value):
    """Display a number or '-' for None / empty."""
    if value is None or value == "":
        return "-"
    return value


def _json_html_safe(s: str) -> str:
    # 轉義所有 <：</script> 會提前關閉標籤，<!-- 與 <script 會讓解析器進入
    # script-data-escaped 狀態而吃掉後面的內容。JSON 字串內 \\u003c 等同 <
    return s.replace("<", "\\u003c")


def tojson_safe(value):
    """Serialize to JSON and mark safe for embedding in <script>."""
    return Markup(_json_html_safe(json.dumps(value, ensure_ascii=False)))


def jsonld(value):
    """Serialize compact JSON-LD and mark safe for embedding in <script>."""
    return Markup(_json_html_safe(json.dumps(value, ensure_ascii=False, separators=(",", ":"))))


def pct_fmt(value, digits=1):
    """Format a decimal fraction (e.g. 0.345) as a percentage string (34.5%).

    Returns '-' for None.  Commonly used for Statcast percentages stored as
    0.XXX in the database.
    """
    # 缺值
    if value is None:
        return "-"
    try:
        # 以十進位乘 100，避免 0.1235 * 100 的浮點尾差落在平手值下方
        scaled = Decimal(str(value)) * 100
    except ArithmeticError:
        # 無法解析成數字
        return "-"
    digits = int(digits)
    return f"{round_half_up(scaled, digits):.{digits}f}%"
