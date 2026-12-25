"""球員列表頁：現役與已離隊。"""

from ..fields.tables import CARD_STRIP
from ..groups import TAIWAN, ListPage
from ..seo import list_structured_data
from ..views.listing import active_cards, retired_cards
from .common import PageUrl, Site, write_page


def _write(site: Site, page: ListPage, cards: list[dict], structured_data=None) -> None:
    html = site.env.get_template("pages/list/list.j2").render(
        page=page,
        cards=cards,
        strips=CARD_STRIP,
        nav_active=page.key,
        seo_title=page.seo_title,
        seo_description=page.seo_description,
        canonical_url=site.env.globals["absolute_url"](page.path),
        structured_data=structured_data,
    )
    write_page(site.out_dir, page.path, html)


def build(site: Site) -> list[PageUrl]:
    active, retired = [], []
    for bundle in site.bundles:
        (retired if bundle[0].mlb_id in site.retired_ids else active).append(bundle)

    cards = active_cards(active, site.year)
    _write(site, TAIWAN.active, cards, structured_data=list_structured_data(
        site.env.globals["absolute_url"], TAIWAN.active, cards,
    ))
    _write(site, TAIWAN.retired, retired_cards(retired))
    return [PageUrl(page.path, site.built_at.date()) for page in TAIWAN.pages]
