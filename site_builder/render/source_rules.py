"""前端原始檔的架構檢查。規則與理由寫在 ``src/CLAUDE.md``，這裡只負責找出違反的地方。

由 build 執行而不是測試：``tests/`` 不進 git，CI 只跑 build。
"""

import posixpath
import re
from pathlib import Path, PurePosixPath
from typing import Iterator, Optional

from jinja2 import Environment, meta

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
    # 字串裡的 https://、"//cdn"、"image/*" 不是註解
    ".js": re.compile(r"""(?<![\w"'`*])/\*.*?\*/|(?<![:"'`])//[^\n]*""", re.S),
    ".j2": re.compile(r"\{#.*?#\}", re.S),
    ".svg": re.compile(r"<!--.*?-->", re.S),
}
TEMPLATES = Environment()
# 路徑由變數組成的 import() 無法在 build 時判斷，不檢查
DYNAMIC_IMPORT = re.compile(r"""\bimport\(\s*["']([^"']+)["']""")
MEDIA = re.compile(r"@media([^{]*)\{", re.I)
# JS 的 matchMedia() 與樣板的 media 屬性
WIDTH_CONDITION = re.compile(r"\(\s*(?:min|max)-width[^)]*\)", re.I)
DEVICE_CONDITION = re.compile(rf"\(--({'|'.join(DEVICE_QUERIES)})\)")
# 去掉正確的條件後還有這些字，代表寫錯；瀏覽器不認得，整段樣式會無聲失效
MALFORMED_CONDITION = re.compile("|".join(("--", *DEVICE_QUERIES)), re.I)
# %23 是 data URL 裡的 #。HTML 的 &#10;、url(#id)、href="#id"、JS 的 #method() 不是色碼
COLOR = re.compile(
    r"""(?:%23|(?<![&.])(?<!url\()(?<!href=["'])#)[0-9a-f]{3,8}(?![\w(-])"""
    r"""|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(\s*[\d.][^)]*\)""", re.I)
CSS_PRELUDE = re.compile(r"([^{};]+)\{")
CSS_STRING = re.compile(r""""[^"]*"|'[^']*'""")
CSS_CLASS = re.compile(r"\.([A-Za-z_][\w-]*)")
WORD = re.compile(r"[A-Za-z_][\w-]*")


class _Source:
    """``src/`` 底下的所有檔案；路徑一律相對 ``src/``，程式碼已去掉註解。"""

    def __init__(self, src_dir: Path):
        files = (f.relative_to(src_dir) for f in sorted(src_dir.rglob("*")) if f.is_file())
        self.paths = [
            PurePosixPath(f.as_posix()) for f in files
            # .DS_Store、編輯器與工具的設定資料夾
            if not any(part.startswith(".") for part in f.parts)
        ]
        self.code = {
            # 保留註解裡的換行，語法錯誤的行號才會正確
            path: COMMENTS[path.suffix].sub(lambda comment: "\n" * comment[0].count("\n"),
                                            (src_dir / path).read_text(encoding="utf-8"))
            for path in self.paths if path.suffix in COMMENTS
        }
        self.bundled_css = {
            PurePosixPath(f.relative_to(src_dir).as_posix())
            for _, pattern in CSS_LAYERS for f in src_dir.glob(pattern)
        }

    def under(self, folder: str) -> list[PurePosixPath]:
        return [path for path in self.paths if path.parts[0] == folder]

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
        # 這種位置的 JS 不會被當成零件，data-component 找不到它
        if len(path.parts) > 4 and path.name.split(".")[0] == path.parent.name:
            yield path, f"組內不再分組，零件請直接放在 components/{group}/"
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
        names = STATIC_IMPORT.findall(code) + DYNAMIC_IMPORT.findall(code)
        # 不是相對路徑的是外部套件
        found = [posixpath.normpath(path.parent / name) for name in names if name.startswith(".")]
    else:
        # 路徑由變數組成的引用是 None，例如分頁圖示
        tree = TEMPLATES.parse(code, filename=str(path))
        found = filter(None, meta.find_referenced_templates(tree))
    return [PurePosixPath(name) for name in found]


def _references(source: _Source) -> Violations:
    for path in source.with_suffix(".js", ".j2"):
        layer, device = _layer(path), device_of(path.name)
        for target in _references_of(source, path):
            inner = _layer(target)
            if target not in source.paths:
                yield path, f"引用了不存在的 {target}"
                continue
            if layer is None or inner is None:
                yield path, f"引用了 {target}，只有 {'、'.join(LAYERS)} 的檔案可以互相引用"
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
            if "width" in condition.lower():
                yield path, f"@media{condition.rstrip()} 自己寫了寬度，請用 (--mobile) 或 (--desktop)"
            if MALFORMED_CONDITION.search(DEVICE_CONDITION.sub("", condition)):
                yield path, (f"@media{condition.rstrip()} 不是有效的裝置條件，"
                             "請寫成 (--mobile) 或 (--desktop)")
            elif devices and device_of(path.name) != "all":
                yield path, f"檔名後綴已經限定裝置，不可再寫 (--{devices[0]})"


    for path in source.with_suffix(".js", ".j2"):
        for condition in WIDTH_CONDITION.findall(source.code[path]):
            yield path, f"{condition} 自己寫了寬度，JS 請用 core/state.js，樣板請分成兩種裝置的檔案"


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
        selectors = CSS_STRING.sub("", " ".join(CSS_PRELUDE.findall(source.code[path])))
        for name in dict.fromkeys(CSS_CLASS.findall(selectors)):
            if name not in words and not name.startswith(prefixes):
                yield path, (f"沒有找到輸出 class {name} 的樣板或 JS。不再使用就刪除樣式；"
                             "名稱由字串組合或由 Python 提供時，請在樣板或 JS 寫出完整名稱")
