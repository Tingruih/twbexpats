"""每種頁面一支產生程式，由 ``site.py`` 依 ``PAGES`` 的順序呼叫。

每支都有 ``build(site: Site) -> list[PageUrl]``，回傳要列在 sitemap 的網址。
"""

from . import not_found, player, player_list

# 順序就是 sitemap 的順序
PAGES = (player_list, player, not_found)
