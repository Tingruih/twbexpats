"""前端靜態檔：合併 CSS、輸出 JS、版本與 import map。

``src/`` 依零件分資料夾，這裡把它們收集成 ``static/`` 底下的檔案：所有 CSS 併成一支
``style.css``（避免一連串阻塞繪製的請求），JS 維持 ES modules 原樣輸出。
"""

import hashlib
import posixpath
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from ..constants import PITCH_TAG_CSS

# CSS 優先順序由低到高。未放進 layer 的樣式會蓋過所有 layer，所以每支檔案都必須歸類。
# mobile 高於所有共用樣式，手機外觀不必靠選擇器的權重去蓋過桌機；
# states 放最後：[hidden] 必須壓過零件自己的 display
CSS_LAYERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("tokens", ("styles/tokens.css",)),
    ("base", ("styles/base.css", "styles/layout.css")),
    ("basic", ("components/basic/*/*.css",)),
    ("composite", ("components/composite/*/*.css",)),
    ("pages", ("styles/pages.css",)),
    ("mobile", ("mobile/tokens.css", "mobile/shell.css", "mobile/components/*/*.css",
                "mobile/pages.css")),
    ("states", ("styles/states.css",)),
)

# 手機版面的分界，與 src/core/state.js、boot.js 相同。src/mobile/ 整層套用一次，
# 裡面的 CSS 不寫 media query
MOBILE_LAYER = "mobile"
MOBILE_QUERY = "(max-width: 768px)"

CSS_FILE = "style.css"
JS_DIR = "js/"
ENTRY_MODULE = f"{JS_DIR}core/main.js"

# 行首的 import／export ... from "路徑"，可跨行。動態的 import(...) 不算：那是刻意延後下載
STATIC_IMPORT = re.compile(
    r"""^(?:import|export)\b(?:[^"'();]*?\bfrom)?\s*["']([^"']+)["']""", re.MULTILINE
)


@dataclass(frozen=True)
class Assets:
    """``files`` 的 key 是相對 ``static/`` 的路徑；``version`` 由內容算出，內容沒變時
    重新建置不會讓瀏覽器重新下載。``imports`` 是每支 JS 直接引用的其他 JS。"""

    files: dict[str, bytes]
    version: str
    imports: dict[str, tuple[str, ...]]

    @property
    def modules(self) -> list[str]:
        return [path for path in self.files if path.startswith(JS_DIR)]

    def components(self) -> dict[str, str]:
        """``{零件名稱: 模組路徑}``，只含與資料夾同名的 JS（零件入口）。

        ``src/mobile/components/`` 裡與共用零件同名的資料夾只放外觀；兩邊都有 JS 時
        ``data-component`` 不知道該啟動哪一個，讓 build 失敗。
        """
        found = {}
        for path in self.modules:
            parts = Path(path).parts
            if "components" not in parts or parts[-1] != f"{parts[-2]}.js":
                continue
            if parts[-2] in found:
                raise ValueError(f"零件 {parts[-2]} 有兩支 JS：{found[parts[-2]]}、{path}")
            found[parts[-2]] = path
        return found

    def preload_modules(self, components: Iterable[str]) -> list[str]:
        """入口與這些零件需要的所有 JS，含間接引用的。

        瀏覽器要下載完一支 JS 才知道它還引用了誰；一次全部列出，才不會逐層請求。
        """
        entries = self.components()
        found = [ENTRY_MODULE, *(entries[name] for name in components)]
        for path in found:      # 走訪時會繼續加長，直到沒有新的引用
            found += [target for target in self.imports[path] if target not in found]
        return found


def content_version(content: bytes) -> str:
    """網址上的 ``?v=``：內容的 SHA-256 前 10 碼，內容沒變就沿用瀏覽器快取。"""
    return hashlib.sha256(content).hexdigest()[:10]


def _bundle_css(src_dir: Path) -> str:
    sections = [f"@layer {', '.join(name for name, _ in CSS_LAYERS)};"]
    for layer, patterns in CSS_LAYERS:
        files = [f for pattern in patterns for f in sorted(src_dir.glob(pattern))]
        css = "\n".join(f.read_text(encoding="utf-8") for f in files)
        if layer == "basic":
            css += f"\n/* 球種標籤顏色：由 constants.py 的 PITCH_TYPES 產生 */\n{PITCH_TAG_CSS}\n"
        if layer == MOBILE_LAYER:
            css = f"@media {MOBILE_QUERY} {{\n{css}\n}}"
        sections.append(f"@layer {layer} {{\n{css}\n}}")
    return "\n".join(sections)


def _static_imports(files: dict[str, bytes]) -> dict[str, tuple[str, ...]]:
    """``{JS 路徑: 它直接引用的 JS 路徑}``；引用的檔案不存在時讓 build 失敗。"""
    imports = {}
    for path, content in files.items():
        if not path.startswith(JS_DIR):
            continue
        targets = dict.fromkeys(
            posixpath.normpath(posixpath.join(posixpath.dirname(path), name))
            for name in STATIC_IMPORT.findall(content.decode("utf-8"))
        )
        missing = [target for target in targets if target not in files]
        if missing:
            raise ValueError(f"{path} 引用了不存在的檔案：{', '.join(missing)}")
        imports[path] = tuple(targets)
    return imports


def collect_assets(src_dir: Path) -> Assets:
    """讀取 ``src/`` 並組出所有靜態檔（不寫檔）。"""
    files = {CSS_FILE: _bundle_css(src_dir).encode("utf-8")}
    scripts = [f for pattern in ("core/*.js", "components/**/*.js", "mobile/components/**/*.js")
               for f in src_dir.glob(pattern)]
    for script in sorted(scripts):
        files[JS_DIR + script.relative_to(src_dir).as_posix()] = script.read_bytes()
    for image in sorted((src_dir / "assets").glob("*.*")):
        files[image.name] = image.read_bytes()

    combined = b"".join(path.encode("utf-8") + b"\0" + content for path, content in files.items())
    return Assets(files, content_version(combined), _static_imports(files))


def write_assets(assets: Assets, static_dir: Path) -> None:
    for path, content in assets.files.items():
        target = static_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)


def import_map(assets: Assets, page_url, static_path: str) -> dict:
    """讓模組之間的相對引用也帶上版本。

    瀏覽器先把 ``../../core/state.js`` 解析成網址再查表，所以 key 用不含版本的網址；
    不支援 import map 的瀏覽器仍會載入同一個檔案，只是沒有版本。
    """
    urls = [page_url(static_path + path) for path in assets.modules]
    return {"imports": {url: f"{url}?v={assets.version}" for url in urls}}
