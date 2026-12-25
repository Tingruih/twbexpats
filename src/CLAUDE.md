# 前端規則

標 [build] 的由 `site_builder/render/source_rules.py` 檢查，違反時 build 失敗。現有零件與呼叫方式見 `docs/frontend_components.md`。

## 放哪裡

| 位置 | 放什麼 | 不可以 |
|---|---|---|
| `pages/` | 這一頁有哪些零件、傳什麼資料 | CSS、JS [build]；排序與計算 |
| `components/<組>/<零件>/` | 零件自己的 HTML、外觀、互動、圖示 | 知道自己在哪一頁、決定自己擺在哪裡 |
| `styles/layout/` | 零件在頁面上的欄數、順序、間距，一頁一支 | 改零件的外觀 |
| `styles/tokens.css` | 所有顏色與共用的值 | 在其他檔案寫色碼 [build] |
| `core/` | 網站怎麼運作；`core/baseball/` 是球種、投球結果、逐球欄位 | 產生畫面 |

新零件先查零件目錄，已有相近的就加變體。真的要新增時依序問，第一個符合的就是它的組：

1. 顯示數據（表格、數值、圖表、逐球、影片）→ `stats/`
2. 介紹球員或球員近況 → `player/`
3. 頁面的框架、導覽、區塊外框 → `shell/`
4. 都不是 → `ui/`

零件名稱全站不可重複，組內不再分組 [build]。出現新的對象（例如比賽）才新增一組，登記在 `render/assets.py` 的 `COMPONENT_GROUPS`。

## 引用方向 [build]

```
pages → shell、player → stats → ui → core/baseball → core
```

- 只能往右引用，可以跳過中間；`shell` 與 `player` 不互相引用；同一組內可以，但不可循環。
- 頁面不引用別的頁面，`pages/base/` 例外。
- 桌機檔與手機檔不互相引用，沒有後綴的檔案不可引用有後綴的。

## 兩種裝置

| 情況 | 寫法 |
|---|---|
| 整支檔案只給一種裝置 | 檔名加 `.desktop` 或 `.mobile`；裡面不再寫裝置條件 [build] |
| 同一支 CSS 裡有些值不同 | 相同的寫在外面，不同的寫在 `@media (--desktop)`、`@media (--mobile)` |

- 不可自己寫寬度 [build]，分界只在 `site_builder/constants.py`。樣板與 JS 只用後綴，不在內容裡判斷裝置。
- 每個值只寫一次。不可寫在外面再讓一種裝置蓋掉，也不可兩邊寫同樣的值。
- 裝置專用的 JS 在頁面上留下的狀態（面板、視窗、`inert`），離開該裝置時要用 `onChange` 收掉：模組啟動後不會卸載。

## 樣式

- class 以零件名稱開頭：`零件__部位`、`零件--變體`。樣板或 JS 沒有輸出的 class 不可留在 CSS [build]，所以 JS 要寫出完整的 class 名稱，不要用字串組合。
- 外層的組一定蓋得過內層的組（`@layer`），不需要提高權重或 `!important`。
- 外層零件只能決定內層零件的位置與大小；要不同外觀時，在內層零件加變體。`collapse--open` 這類狀態 class 是公開介面，其他零件可以依它改變自己的外觀。
- 零件的根元素不設外距。要延伸到外框邊緣時用負的 `--bleed`（由 `section` 提供，沒有時當作 0）。

## 改完

- 新增或修改零件、macro、共用 JS 函式：更新 `docs/frontend_components.md`。
- 在瀏覽器確認兩種裝置，包含開著面板、選單或影片時把手機轉橫。
