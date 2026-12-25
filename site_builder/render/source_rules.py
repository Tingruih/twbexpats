"""前端原始檔的架構檢查。規則與理由寫在 ``src/CLAUDE.md``，這裡只負責找出違反的地方。

由 build 執行而不是測試：``tests/`` 不進 git，CI 只跑 build。
"""

import posixpath
import re
from pathlib import Path, PurePosixPath
from typing import Iterator, Optional

from .assets import COMPONENT_GROUPS, CSS_LAYERS, DEVICE_QUERIES, STATIC_IMPORT, device_of

# 引用方向由內到外，只能引用自己這一層或更內層的檔案
LAYERS = ("core", "core/baseball", *(f"components/{group}" for group in COMPONENT_GROUPS), "pages")
# 都在 stats 之外，但不互相引用
SEPARATE = {"components/player", "components/shell"}
TOKENS = "styles/tokens.css"

CODE = (".css", ".js", ".j2")
MARKUP = (".js", ".j2", ".svg")     # 會輸出 class 的檔案

COMMENTS = {
    ".css": re.compile(r"/\*.*?\*/", re.S),
    # 網址裡的 // 不是註解
    ".js": re.compile(r"/\*.*?\*/|(?<!:)//[^\n]*", re.S),
    ".j2": re.compile(r"\{#.*?#\}", re.S),
    ".svg": re.compile(r"<!--.*?-->", re.S),
}
TEMPLATE_REFERENCE = re.compile(r"\{%-?\s*(?:import|include|from|extends)\s+'([^']+)'")
MEDIA = re.compile(r"@media([^{]*)\{")
DEVICE_CONDITION = re.compile(r"\(--([\w-]*)\)")
# HTML 的 &#10; 不是色碼
COLOR = re.compile(r"(?<!&)#[0-9a-fA-F]{3,8}\b|\b(?:rgb|hsl)a?\(\s*\d")
CSS_PRELUDE = re.compile(r"([^{};]+)\{")
CSS_CLASS = re.compile(r"\.([A-Za-z_][\w-]*)")
WORD = re.compile(r"[A-Za-z_][\w-]*")


class _Source:
    """``src/`` 底下的所有檔案；路徑一律相對 ``src/``，程式碼已去掉註解。"""

    def __init__(self, src_dir: Path):
        self.paths = [
            PurePosixPath(f.relative_to(src_dir).as_posix())
            for f in sorted(src_dir.rglob("*"))
            # .DS_Store 等系統檔案
            if f.is_file() and not f.name.startswith(".")
        ]
        self.code = {
            path: COMMENTS[path.suffix].sub("", (src_dir / path).read_text(encoding="utf-8"))
            for path in self.paths if path.suffix in COMMENTS
        }
        self.bundled_css = {
            PurePosixPath(f.relative_to(src_dir).as_posix())
            for _, pattern in CSS_LAYERS for f in src_dir.glob(pattern)
        }

    def under(self, folder: str, *suffixes: str) -> list[PurePosixPath]:
        return [path for path in self.paths
                if path.parts[0] == folder and (not suffixes or path.suffix in suffixes)]

    def with_suffix(self, *suffixes: str) -> list[PurePosixPath]:
        return [path for path in self.code if path.suffix in suffixes]


def find_violations(src_dir: Path) -> list[str]:
    """所有違反規則的地方，每一項寫明檔案、違反什麼、應該怎麼做；沒有違反時是空清單。"""
    source = _Source(src_dir)
    return [
        f"{path}：{message}"
        for rule in (_locations, _references, _cycles, _media, _colors, _unused_classes)
        for path, message in rule(source)
    ]


Violations = Iterator[tuple[object, str]]


def _locations(source: _Source) -> Violations:
    groups: dict[str, dict] = {}    # 零件 -> 它所在的組，依出現順序
    for path in source.under("components"):
        if len(path.parts) < 4 or path.parts[1] not in COMPONENT_GROUPS:
            yield path, f"零件的檔案放在 components/<組>/<零件>/，組別是 {'、'.join(COMPONENT_GROUPS)}"
            continue
        group, component = path.parts[1:3]
        groups.setdefault(component, {})[group] = True
    for component, found in groups.items():
        if len(found) > 1:
            yield component, f"{'、'.join(found)} 都有這個零件，名稱全站不可重複"
    for path in source.under("pages"):
        if path.suffix != ".j2":
            yield path, ("pages/ 只放樣板。零件的樣式與 JS 寫在零件自己的資料夾，"
                         "零件在頁面上的位置寫在 styles/layout/")
    for path in source.with_suffix(".css"):
        # 其他兩個資料夾放錯位置時，上面已經說明
        if path not in source.bundled_css and path.parts[0] not in ("components", "pages"):
            yield path, "這個位置的樣式不會收進 style.css，請放在零件的資料夾或 styles/layout/"
    for path in source.with_suffix(*CODE):
        extra = path.name.split(".")[1:-1]
        if extra and (len(extra) > 1 or extra[0] not in DEVICE_QUERIES):
            yield path, f"檔名後綴只能是 {'、'.join(f'.{device}' for device in DEVICE_QUERIES)}"


def _layer(path: PurePosixPath) -> Optional[str]:
    """路徑所在的層；不在引用規則內的檔案（styles、assets）回傳 ``None``。"""
    return next((layer for layer in reversed(LAYERS) if path.is_relative_to(layer)), None)


def _references_of(source: _Source, path: PurePosixPath) -> list[PurePosixPath]:
    code = source.code[path]
    if path.suffix == ".js":
        found = (posixpath.normpath(path.parent / name) for name in STATIC_IMPORT.findall(code))
    else:
        found = TEMPLATE_REFERENCE.findall(code)
    return [PurePosixPath(name) for name in found]


def _references(source: _Source) -> Violations:
    for path in source.with_suffix(".js", ".j2"):
        layer, device = _layer(path), device_of(path.name)
        for target in _references_of(source, path):
            inner = _layer(target)
            if layer is None or inner is None:
                yield path, f"引用了 {target}，樣板與 JS 只能放在 {'、'.join(LAYERS)}"
                continue
            if {layer, inner} == SEPARATE:
                yield path, f"引用了 {target}，player 與 shell 不互相引用，請由頁面組合"
            elif LAYERS.index(inner) > LAYERS.index(layer):
                yield path, f"{layer} 不可引用較外層的 {target}，請把共用的部分移到內層"
            elif layer == "pages" == inner and target.parts[1] not in (path.parts[1], "base"):
                yield path, f"引用了別的頁面 {target}，請把共用的部分做成零件"
            if device_of(target.name) not in ("all", device):
                yield path, f"引用了只給一種裝置的 {target}，只有同一種裝置後綴的檔案可以引用它"


def _cycles(source: _Source) -> Violations:
    graph = {path: _references_of(source, path) for path in source.with_suffix(".js", ".j2")}
    finished = set()

    def visit(path: PurePosixPath, trail: tuple) -> Violations:
        if path in trail:
            loop = (*trail[trail.index(path):], path)
            yield path, f"循環引用：{' → '.join(map(str, loop))}"
        elif path not in finished:
            for target in graph.get(path, ()):
                yield from visit(target, (*trail, path))
            finished.add(path)

    for path in graph:
        yield from visit(path, ())


def _media(source: _Source) -> Violations:
    for path in source.with_suffix(".css"):
        for condition in MEDIA.findall(source.code[path]):
            devices = DEVICE_CONDITION.findall(condition)
            if "width" in condition:
                yield path, f"@media{condition.rstrip()} 自己寫了寬度，請用 (--mobile) 或 (--desktop)"
            if unknown := [name for name in devices if name not in DEVICE_QUERIES]:
                yield path, f"沒有 (--{unknown[0]}) 這個條件，請用 (--mobile) 或 (--desktop)"
            elif devices and device_of(path.name) != "all":
                yield path, f"檔名後綴已經限定裝置，不可再寫 (--{devices[0]})"


def _colors(source: _Source) -> Violations:
    for path, code in source.code.items():
        if str(path) == TOKENS or path.parts[0] == "assets":    # logo 自己有顏色
            continue
        for color in dict.fromkeys(COLOR.findall(code)):
            yield path, f"色碼 {color} 請在 {TOKENS} 設成變數"


def _unused_classes(source: _Source) -> Violations:
    words = {word for path in source.with_suffix(*MARKUP) for word in WORD.findall(source.code[path])}
    # x--{{ variant }}、x--${kind}：後半由資料決定，只確認前半
    prefixes = tuple(word for word in words if word.endswith("--"))
    for path in source.with_suffix(".css"):
        selectors = " ".join(CSS_PRELUDE.findall(source.code[path]))
        for name in dict.fromkeys(CSS_CLASS.findall(selectors)):
            if name not in words and not name.startswith(prefixes):
                yield path, f"沒有任何樣板或 JS 輸出 class {name}，請刪除這個樣式"
