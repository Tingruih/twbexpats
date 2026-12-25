"""每種頁面一支產生程式，由 ``site.py`` 依 ``PAGES`` 的順序呼叫。

每支都有 ``build(site: Site) -> list[PageUrl]``，回傳要列在 sitemap 的網址。
"""

from . import not_found, player, player_list

# 順序就是 sitemap 的順序。球員頁會就地修改 site.bundles（見 common.py 的 Site），
# 調整順序時要確認其他頁面不受影響
PAGES = (player_list, player, not_found)
