"""Jinja2 environment configuration for static site generation.

URL strategy: 站內連結是以 *base_url* 為前綴的 absolute-path URL
（GitHub Pages 子路徑部署傳 "/repo/"）；canonical/sitemap 等對外網址一律以
*site_url* 為前綴。兩者在 CI 都來自 actions/configure-pages，見 docs/custom_domain.md。

樣板根目錄是 ``src/``，引用時寫完整路徑（``components/basic/tag/tag.j2``）。
"""

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from ..constants import SITE_URL, SRC_DIR
from .filters import jsonld, pct_fmt, pitch_legend, tojson_safe
from .groups import GROUPS
from .urls import STATIC_PATH, make_absolute_url, make_url_helpers, normalize_base_url


def create_jinja_env(
    template_dir=None,
    base_url="/",
    site_url=SITE_URL,
    asset_version="",
):
    """Create and return a configured Jinja2 Environment."""
    base_url = normalize_base_url(base_url)
    page_url, static_url = make_url_helpers(base_url, asset_version)
    site_root, absolute_url = make_absolute_url(site_url)

    env = Environment(
        loader=FileSystemLoader(template_dir or str(SRC_DIR)),
        autoescape=select_autoescape(["html", "j2"]),
        trim_blocks=True,
        lstrip_blocks=True,
        # 打錯變數名時 build 失敗，而不是默默輸出空白
        undefined=StrictUndefined,
    )

    env.filters["jsonld"] = jsonld
    env.filters["pct_fmt"] = pct_fmt
    env.filters["pitch_legend"] = pitch_legend
    env.filters["tojson_safe"] = tojson_safe

    env.globals["GROUPS"] = GROUPS
    env.globals["STATIC_PATH"] = STATIC_PATH
    env.globals["absolute_url"] = absolute_url
    env.globals["base_url"] = base_url
    env.globals["page_url"] = page_url
    env.globals["site_url"] = site_root
    env.globals["static_url"] = static_url

    return env
