"""Static-site rendering (SQLite → Jinja2 → HTML).

Submodules:
    site      — the build_static_site entry point
    pages     — 每種頁面一支產生程式
    tabs      — 分頁與區塊的登記表
    parts     — 依登記表輸出區塊與逐年內容檔
    fields    — 欄位定義（型別、指標、表格）
    views     — 頁面資料整理，輸出純資料
    groups    — 球員群組的文案與 SEO
    assets    — 合併 CSS、輸出 JS、版本與 import map
    source_rules — src/ 的架構檢查，違反時 build 失敗
    env       — Jinja2 environment factory
    filters   — custom Jinja2 filters
    urls      — URL factories (page/static/absolute, headshot CDN)
    seo       — structured data, sitemap/robots
    pitch_log — per-game pitch-log JSON payloads
"""

from .site import build_static_site  # noqa: F401
