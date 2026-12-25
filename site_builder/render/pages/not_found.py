"""找不到頁面時顯示的 404。"""

from .common import PageUrl, Site


def build(site: Site) -> list[PageUrl]:
    """GitHub Pages 規定放在根目錄的 ``404.html``；不列入 sitemap。"""
    html = site.env.get_template("pages/not-found/not-found.j2").render()
    (site.out_dir / "404.html").write_text(html, encoding="utf-8")
    return []
