"""前端靜態檔：合併 CSS、輸出 JS、版本與 import map。

``src/`` 依零件分資料夾，這裡把它們收集成 ``static/`` 底下的檔案：所有 CSS 併成一支
``style.css``（避免一連串阻塞繪製的請求），JS 維持 ES modules 原樣輸出。
"""

import hashlib
from dataclasses import dataclass
from pathlib import Path

from ..constants import PITCH_TAG_CSS

# CSS 優先順序由低到高。未放進 layer 的樣式會蓋過所有 layer，所以每支檔案都必須歸類。
# states 放最後：[hidden] 必須壓過零件自己的 display
CSS_LAYERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("tokens", ("styles/tokens.css",)),
    ("base", ("styles/base.css", "styles/layout.css")),
    ("basic", ("components/basic/*/*.css",)),
    ("composite", ("components/composite/*/*.css",)),
    ("states", ("styles/states.css",)),
)

CSS_FILE = "style.css"
JS_DIR = "js/"


@dataclass(frozen=True)
class Assets:
    """``files`` 的 key 是相對 ``static/`` 的路徑；``version`` 由內容算出，內容沒變時
    重新建置不會讓瀏覽器重新下載。"""

    files: dict[str, bytes]
    version: str

    @property
    def modules(self) -> list[str]:
        return [path for path in self.files if path.startswith(JS_DIR)]

    @property
    def core_modules(self) -> list[str]:
        """每一頁都會用到的模組，預先載入以免依引用關係逐層請求。"""
        return [path for path in self.modules if path.startswith(f"{JS_DIR}core/")]

    def components(self) -> dict[str, str]:
        """``{零件名稱: 模組路徑}``，只含與資料夾同名的 JS（零件入口）。"""
        found = {}
        for path in self.modules:
            parts = Path(path).parts
            if parts[1] == "components" and parts[-1] == f"{parts[-2]}.js":
                found[parts[-2]] = path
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
        sections.append(f"@layer {layer} {{\n{css}\n}}")
    return "\n".join(sections)


def collect_assets(src_dir: Path) -> Assets:
    """讀取 ``src/`` 並組出所有靜態檔（不寫檔）。"""
    files = {CSS_FILE: _bundle_css(src_dir).encode("utf-8")}
    for script in sorted([*src_dir.glob("core/*.js"), *src_dir.glob("components/**/*.js")]):
        files[JS_DIR + script.relative_to(src_dir).as_posix()] = script.read_bytes()
    for image in sorted((src_dir / "assets").glob("*.*")):
        files[image.name] = image.read_bytes()

    combined = b"".join(path.encode("utf-8") + b"\0" + content for path, content in files.items())
    return Assets(files, content_version(combined))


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
