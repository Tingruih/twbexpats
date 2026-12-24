"""球員群組：列表頁與選單的文案、SEO。目前只有台灣。

只有選單依 ``GROUPS`` 產生。加入第二個國家時，``site.py`` 的列表頁與 sitemap、``seo.py`` 的
名稱、名冊路徑都還是台灣專用，要一起改（``docs/frontend_components.md`` 第 1 節）。
"""

from dataclasses import dataclass

from .urls import RETIRED_INDEX_PATH


@dataclass(frozen=True)
class ListPage:
    """``path`` 相對網站根目錄；``sortable`` 的列表頁提供層級／最近出賽排序，
    其餘在控制列顯示 ``heading`` 與 ``description``。"""

    key: str
    path: str
    nav_label: str
    nav_desc: str
    empty: str
    seo_title: str
    seo_description: str
    sortable: bool = False
    heading: str = ""
    description: str = ""


@dataclass(frozen=True)
class Group:
    key: str
    active: ListPage
    retired: ListPage

    @property
    def pages(self) -> tuple[ListPage, ListPage]:
        return self.active, self.retired


TAIWAN = Group(
    key="tw",
    active=ListPage(
        key="tw-active",
        path="",
        nav_label="現役球員",
        nav_desc="今年曾在 MLB/MiLB 隊伍上",
        empty="尚無球員資料，資料尚未同步。",
        seo_title="TwbExpats | 台灣旅美棒球員 MLB/MiLB Stats Tracker",
        seo_description=(
            "TwbExpats tracks 台灣旅美棒球員 / Taiwanese baseball players in MLB and MiLB, "
            "including game logs, pitching stats, batting stats, and advanced metrics."
        ),
        sortable=True,
    ),
    retired=ListPage(
        key="tw-retired",
        path=RETIRED_INDEX_PATH,
        nav_label="已離美職體系",
        nav_desc="旅美生涯已結束的球員",
        empty="目前沒有已離隊球員。",
        seo_title="已離美職體系球員 / Retired Players | TwbExpats",
        seo_description=(
            "TwbExpats 追蹤已結束旅美生涯的台灣棒球員 / Taiwanese baseball players "
            "who have left the MLB/MiLB system, with their career-combined stats "
            "and the highest level each player reached."
        ),
        heading="已離美職體系球員",
        description="卡片數據為生涯合計，層級徽章顯示該球員生涯的最高層級",
    ),
)

GROUPS = (TAIWAN,)
