# 前端架構重構 — 設計文檔

日期：2026-12-24
狀態：待審閱
移出本次範圍的項目：`docs/frontend-followups.md`

---

## 1. 目標與範圍

### 1.1 為什麼做

現在的前端難以維護：同一件事寫好幾份，桌機和手機各一套，agent 加功能時容易再造一套。之後要加的功能（1.4）會讓情況更糟，所以先把架構整理好。

### 1.2 要改進的 7 件事

1. **兩份 DOM 變一份**：頁面只掛目前裝置的版面。
2. **分先後載入**：先顯示球員資料，閒置時再準備其他分頁。一張登記表寫明每個分頁有哪些區塊、從哪裡載入。
3. **切換邏輯統一**：角色、裝置、年份共用一個載入器。
4. **欄位只定義一次**：名稱、說明、公式、格式集中在一份指標定義。
5. **共用零件取代重複程式碼**：每種東西只有一個零件。
6. **職責分開**：Python 整理資料，樣板只負責顯示。
7. **agent 不再重造工具**：有零件目錄，並在 `CLAUDE.md` 寫明規則。

### 1.3 不變的事

這是重構。畫面、數據、功能、網址都維持現狀，只有下列差異是允許的：

| 差異 | 原因 |
|---|---|
| 空狀態的文字與樣式統一 | 共用 `status` 零件 |
| 缺值一律顯示 `-`（現在混用 `-` 與 `—`） | 由數值型別決定 |
| 同一名稱的不同寫法統一（7.5） | 指標只定義一次 |
| 分歧的欄位說明統一為一份 | 同上 |
| 手機配球色條改用 `constants.py` 的球種顏色 | 移除手抄的舊色 |
| 網路很慢或抓取失敗時，顯示載入中或重試按鈕。一般情況看不到（6.6） | 逐年內容改為另外載入 |
| 桌機切換分頁時也更新網址 `?tab=` | 桌機與手機共用 `tabs` |
| 第一個分頁統一稱為「球員資料」（手機現在是「個人資料」） | 同上 |

### 1.4 要容得下的擴充

本次不實作，但架構必須讓它們以「新增檔案＋登記」完成（第 12 節）：

- 數據計算說明文檔
- 其他國家的球員
- 新的數據圖表
- 新的進階數據表
- 一週內所有球員的出賽報告

### 1.5 不做

- 數據計算、資料庫、同步流程、圖表資料的算法與存放位置
- 手機 UI 重新設計：現有手機版面原樣搬移，只確保之後能單獨修改
- 退役球員網址合併
- 前端框架、Bootstrap、多語系、排行榜、球員比較

維持 Jinja2＋自有 CSS＋原生 ES modules，不需要 Node。

### 1.6 影響範圍

| 模組 | 是否更動 |
|---|---|
| `src/` | 全面重整（`data/roster.json` 不動） |
| `site_builder/render/` | 重整 |
| `site_builder/graph/season_trend.py` | 只移除顯示名稱（7.4），計算不動 |
| `site_builder/constants.py` | 只改 `src/` 相關路徑常數 |
| `site_builder/stats/`、`sync/`、`db/`、`api/`、`graph/` 其餘、`roster.py` | 不動 |
| `CLAUDE.md` | 加入前端規則 |
| `tests/`、`.github/workflows/` | 不動；`tests/` 維持不進 git |

---

## 2. 現況問題

數字量自本機 `dist/`（2026-11-25 建置，103 個球員頁）。

### 2.1 頁面過大

- 39 頁超過 1 MB，最大 5.77 MB、112,936 個元素。
- 瓶頸是元素數量，不是傳輸量：最大頁 gzip 後只有 238 KB。
- 桌機與手機版面同時輸出，再用 CSS 隱藏一份。最大頁中桌機約 34,000 個元素，手機約 75,000 個。
- 所有年份一次輸出。比賽紀錄（桌機加手機）約佔全部球員頁 HTML 的一半。
- 兩種版面的所有圖表在載入時全部畫完，包含看不到的年份與層級。

### 2.2 沒有地方說明「哪個分頁載入什麼」

- 每個球員頁都載入 20 多支站內 JS，不分裝置與分頁。
- 切換內容有三套做法：切角色是搬移 DOM（`role-toggle.js`），切裝置是 CSS 隱藏（`mobile.css`），切年份是 `display:none`（`filters.js`）。

### 2.3 重複

- `tab_stats.j2`、`tab_advanced.j2` 的每個欄位在合計列與明細列各寫一次，手機樣板又各寫一次。
- 欄位說明在樣板中寫了約 190 次，內容已經分歧。
- `charts.js` 去除註解與空行後 167 行，有 144 行與 `m-charts.js` 相同。
- `mcell` macro 定義三次；「數值＋標籤」約 7 種寫法；空狀態約 11 種；「標題＋面板」5 種。
- `index.j2` 與 `retired.j2` 的球員卡片幾乎整段相同。
- 球種顏色在 `mobile/m-advanced.css` 手抄一份，已與 `constants.py` 不一致。
- 走勢圖的指標名稱另外寫在 `graph/season_trend.py` 與 `util.js`，同一指標有 `Avg EV` 與 `Exit Velocity` 兩種叫法。

### 2.4 職責混雜

- `render/pages.py` 815 行，同時處理資料整理、CSS 合併、頁面渲染與寫檔。
- 樣板內含資料邏輯：合計列重排寫了 6 次，wRC+ 的備援欄位判斷也在樣板裡。

### 2.5 沒有給 agent 的前端規則

- 沒有前端零件清單，agent 無從得知已有什麼。
- `CLAUDE.md` 的規則只涵蓋 `site_builder/`，沒有提到前端。

---

## 3. 兩份 DOM 的解法

| 做法 | 取捨 | 結論 |
|---|---|---|
| 一份 HTML，用 CSS 把表格變成卡片 | 檔案最少。但手機的欄位、順序、分組都與桌機不同，客製化會被表格結構綁住 | 不採用 |
| 只輸出 JSON，由 JS 畫表格或卡片 | 資料只有一份。但樣板會分散在 Jinja 與 JS，格式化也要寫兩套 | 不採用 |
| **同一份資料，兩個獨立樣板，只掛一份** | 會產生兩份 HTML 檔案內容，但 DOM 只有一份，兩種裝置互不影響 | **採用** |

採用後的規則：

- 只靠 CSS 就能處理的版面差異（hero、個人資料、圖表外框），維持一份 HTML。
- 欄位或結構不同的區塊，分成 `.desktop.j2` 與 `.mobile.j2`，讀同一份資料。

代價：不執行 JS 的爬蟲讀不到歷年表格。hero 與個人資料（含生涯、本季數據）仍直接在 HTML 裡。

---

## 4. 分層與依賴

```
src/       pages  ->  components/composite  ->  components/basic  ->  core、styles

render/    site.py  ->  tabs.py  ->  views/  ->  stats/、graph/（只讀結果）
                    ->  parts.py ->  fields/
```

1. 只能往下引用。`basic` 不引用 `composite`，`core` 不引用任何零件。
2. 樣板不做資料判斷。排序、合併、備援值、是否為空，都在 `views/` 決定。
3. `views/` 只輸出純資料（dict、list、dataclass），不含 HTML。
4. 零件不知道自己在哪一頁、是哪位球員，需要的東西由參數傳入。
5. `pages/` 只有樣板，負責組裝頁面內容，不放 CSS 與 JS。需要樣式或行為時，做成零件；零件在頁面上的位置寫在 `styles/pages.css`。

---

## 5. 區塊與登記表

**區塊**是「一起載入、共用同一列篩選」的最小單位，例如一張歷年表格、一組球種圖表。`render/tabs.py` 登記所有分頁與區塊，是「哪裡放什麼、從哪裡載入」的唯一來源。build 依它產生檔案，前端也依它載入。

### 5.1 `Block`

```python
@dataclass(frozen=True)
class Block:
    key: str                             # 樣板檔名、片段檔名，不可重複
    title: str | dict[str, str] | None   # 依角色不同時用 {PITCHER: ..., BATTER: ...}
    view: Callable                       # 收 RoleData，回傳資料；沒有資料時回傳 None
    table: str | dict | None = None      # 直接套用 stat-table／手機表格零件，不需要樣板
    charts: tuple[str, ...] = ()         # 輸出 JSON，由 charts 零件畫
    split: Split = NONE                  # NONE：隨主頁；YEAR：每年一檔
    filters: tuple[Filter, ...] = ()     # 年份以外的篩選：LEVEL、SIDE、STAT
    per_role: bool = True                # False：兩個角色共用一份
    empty: str | None = None             # 沒資料時的文字；None 代表整個區塊不輸出
```

- `RoleData` 是一位球員、一個角色的資料，內容等同現在 `_build_role_view()` 的回傳值。
- `split=YEAR` 時，`view` 回傳 `{年份: 資料}`，年份由新到舊，也就是年份選單的選項。
- `view` 只負責挑資料，再交給 `views/rows.py` 等整理函式。**整理函式的參數只能是資料列或逐球清單，不可收球員或頁面**，其他頁面才能重複使用。現有的 `compute_statcast(role, pitches)` 就是這種形式。

### 5.2 樣板怎麼決定

依序判斷，組合不合法時 build 直接失敗：

| 條件 | 版面 |
|---|---|
| 有 `charts` | 不需要樣板，兩種裝置共用一份 JSON |
| 有 `table` | 桌機用 `stat-table`，手機依該表的設定用 `stat-matrix` 或 `stat-rows` |
| 有 `<key>.desktop.j2` 與 `<key>.mobile.j2` | 各用各的；只有其中一個時報錯 |
| 有 `<key>.j2` | 兩種裝置共用 |

之後要客製某張表的手機版，只需要為該區塊補上樣板，不影響桌機、資料與載入。

### 5.3 登記內容

| 分頁 | 區塊 | 樣板 | 載入 | 篩選 |
|---|---|---|---|---|
| 球員資料 | `profile`、`next_game`、`transactions`（兩角色共用）、`career` | 共用一份 | 隨主頁 | — |
| 基礎數據 | `season_stats` | `table` | 隨主頁 | — |
| 比賽紀錄 | `gamelogs` | 桌機、手機各一 | 每年一檔 | 年份、層級 |
| 進階數據 | `season_advanced`、`statcast`、`discipline`、`batted_ball` | `table` | 隨主頁 | — |
| 進階數據 | `arsenal` | 桌機、手機各一 | 每年一檔 | 年份、層級、左右 |
| 守備數據 | `fielding` | `table` | 隨主頁 | — |
| 數據圖表 | `season_trend` | `charts=("trend",)` | 每年一檔 | 數據、年份、層級 |
| 數據圖表 | `pitch_charts` | `charts=("usage", "movement", "plinko")` | 每年一檔 | 年份、層級 |

```python
Tab("advanced", "進階數據", blocks=[
    Block("season_advanced", "歷年進階數據", view=season_rows, empty="尚無數據",
          table={PITCHER: "advanced_pitching", BATTER: "advanced_batting"}),
    Block("statcast", "Statcast 概覽", view=statcast_rows, empty="尚無 Statcast 數據",
          table={PITCHER: "statcast_pitching", BATTER: "statcast_batting"}),
    ...
    Block("arsenal", {PITCHER: "投球球種分析", BATTER: "對戰球種分析"},
          view=arsenal, split=YEAR, filters=(LEVEL, SIDE)),
])
```

### 5.4 空狀態

- 沒有資料時，以 `status` 取代整個區塊內容，不顯示空的篩選列或只有表頭的表格。
- `Block.empty` 為 `None` 時，整個區塊不輸出。球員沒有 Statcast 時，只有 `statcast` 顯示訊息，其餘三個區塊不出現，與現況相同。
- `Tab.empty` 是分頁內所有區塊都沒有輸出時的文字，用於數據圖表。

---

## 6. 載入

### 6.1 內容放在哪裡

| 種類 | 位置 |
|---|---|
| 隨主頁、共用一份 | 直接寫在主頁 HTML |
| 隨主頁、兩種版面 | 主頁內的 `<template data-layout="desktop｜mobile">`，不算在 DOM 內 |
| 每年一檔的 HTML | `data/parts/<mlb_id>/<role>/<block>-<year>.<desktop｜mobile>.html`；共用一份時省略裝置 |
| 每年一檔的圖表 | `data/parts/<mlb_id>/<role>/<block>-<year>.json` |
| 逐球紀錄 | `data/pitchlogs/…`，維持現狀 |

- 路徑由 `urls.py` 產生。第一層資料夾是內容的擁有者，球員頁用 `mlb_id`，其他頁面可用自己的名稱。
- 路徑必須包含角色：22 位雙角色球員的兩份內容才不會互相覆蓋。
- 路徑不放在 `player/<id>/` 底下，球員在現役與退役之間轉換時不受影響。

隨主頁的歷年表格體積小：桌機加手機的中位數約 100 KB，壓縮後約 8 KB。以現有 `dist` 推估，移走逐年內容與圖表後，主頁中位數約 148 KB，最大約 834 KB。

### 6.2 區塊外框

每個區塊由 `block` 零件輸出外框：標題、篩選列、內容容器，以及該區塊各年份的網址。

```html
<section data-component="block" data-block="arsenal" data-role="pitcher">
  <h3>投球球種分析</h3>
  <!-- filter-bar -->
  <div class="block__body"></div>
  <script type="application/json" class="block__sources">
    {"2026": {"levels":  [["_combined", "All Levels"], ["MLB", "MLB"], ["AAA", "AAA"]],
              "desktop": "/data/parts/678906/pitcher/arsenal-2026.desktop.html?v=…",
              "mobile":  "/data/parts/678906/pitcher/arsenal-2026.mobile.html?v=…"}}
  </script>
</section>
```

- 外框不隨年份或裝置重建，所以篩選的選擇會保留。
- 各年份的層級選項寫在外框裡，內容還沒到之前，標題與篩選列就已經完整。
- 區塊只認得自己的外框，不知道球員與頁面，任何頁面都能放。
- JS 不自行組路徑。

### 6.3 載入器

`block` 零件的 `loadPart` 是取得內容的唯一入口，下載用 `core/net.js`。依「區塊、角色、裝置、年份」找內容：外框內有對應的 `<template>` 就用它，否則抓 `block__sources` 的網址。

- 換下來的內容從 DOM 移除，但保留在記憶體。切回來時，展開狀態與已畫好的圖表都還在。
- 同一份內容只抓一次。快速切換時，忽略較晚回來的舊回應。
- 內容放進頁面後呼叫 `mountAll(container)` 啟動裡面的零件。
- 正在下載的內容被點到時，沿用同一個請求並提前到最優先。
- 失敗時以 `status` 顯示訊息與重試按鈕。

### 6.4 載入順序

原則：**先讓使用者看到第一個畫面，再趁閒置準備他可能點的東西，最後才是不一定用得到的。**

各內容壓縮後的大小（量自現有 `dist`）：

| 內容 | 中位數 | 最大 |
|---|---|---|
| 比賽紀錄，最新一年 | 1.7 KB | 7 KB |
| 球種分析，最新一年 | 0.3 KB | 10 KB |
| 走勢圖資料，最新一年 | 0.8 KB | 10 KB |
| 球種圖表資料，最新一年 | 0.4 KB | 25 KB |
| **以上合計** | **約 4 KB** | **約 40 KB** |
| 其他年份，每檔 | 1.6 KB | 9 KB |
| 逐球紀錄，每場 | 0.3 KB | 6 KB |

所有分頁的最新一年加起來仍然很小，所以全部預載。舊年份的檔案也小，但數量多而且多半不會看，點了才抓。

**第 1 階段：立即**

- hero 與目前分頁。沒有指定分頁時，就是球員資料，它直接寫在 HTML 裡，不等 JS。
- hero 與球員資料排在 HTML 最前面，其他分頁（含歷年表格的 `<template>`）接在後面，瀏覽器不必等整頁下載完就能先顯示。
- 網址帶 `?tab=` 時，該分頁的內容屬於這個階段，不等閒置。
- 分頁按鈕等一開始就能操作的零件，JS 以 `modulepreload` 提前下載（各頁樣板的 `preload_components`），否則畫面出現後約 0.2 秒內點了沒反應。頁面決定哪些零件要馬上能用，`assets.py` 依 `import` 算出因此要先下載哪些檔案。

**第 2 階段：頁面載入完成後，等瀏覽器閒置，一起下載**

- 比賽紀錄、球種分析、走勢圖、球種圖表的最新一年，以及它們的 JS。有走勢圖時包含 Chart.js。
- KaTeX：打開有公式的分頁後，閒置時才下載。手機沒有公式，不會下載。

- 只處理目前的角色與裝置。切換後，對新的角色或裝置重跑一次。
- 只下載並解析好，點到分頁時才掛進頁面、畫圖，避免 DOM 變大。
- 隨主頁的歷年表格不先掛：內容已在頁面內，點到才掛一樣快；先掛反而讓最大頁（手機）從約 900 個元素變成約 9,500 個。
- 不排序也不排隊：壓縮後合計最多約 28 KB（不含 JS 與外部套件），同一網址只抓一次，失敗時等真正要顯示再抓。

**第 3 階段：使用者快要用到時**

| 內容 | 時機 |
|---|---|
| 逐球紀錄 | 按下某一場的瞬間（滑鼠或觸控）就開始抓 |
| 球員頁 HTML | 在列表頁，滑鼠停在球員卡片上或按下時。使用瀏覽器的 speculation rules，不支援的瀏覽器照常點擊載入 |

**不預載**

| 內容 | 原因 |
|---|---|
| 舊年份的比賽紀錄、球種分析、圖表 | 檔案多，多半不會看；單檔很小，點了再抓即可 |
| 另一種裝置的版面 | 幾乎用不到 |
| 另一個角色的逐年內容 | 切換後才抓；歷年表格已在頁面內，立即可見 |
| 逐球影片 | 檔案大，點了才查詢 |
| 還沒按下的逐球紀錄 | 一季上百場，多數人只看幾場。捲完整頁會發約 100 個請求，Fast 4G 下每場只省約 0.1 秒 |

逐球紀錄的規則取代現況：桌機現在會預載整年所有場次（最多 131 個請求），手機只預載前 8 場且換年份後不再預載。代價是慢速網路（Slow 4G）展開一場約需 0.5 秒，會看到「載入中」。

### 6.5 什麼動作載入什麼

預載已完成時，下列動作都不需要等待網路，除非表中註明。

| 動作 | 發生的事 |
|---|---|
| 打開首頁、退役列表 | 該頁 HTML；頭像捲到才載入 |
| 打開球員頁 | 第 1 階段；接著第 2 階段 |
| 點基礎數據、守備數據 | 直接顯示 |
| 點進階數據 | 直接顯示歷年表格；掛上球種分析最新一年 |
| 點比賽紀錄 | 掛上最新一年 |
| 點數據圖表 | 用已下載的 JSON 畫圖 |
| 展開一場比賽 | **發一次請求**，顯示該場逐球紀錄；看過的場次不再抓 |
| 換層級、左右 | 在已載入的內容中切換 |
| 換年份 | **發一次請求**，抓該區塊該年份的檔案；看過的年份不再抓 |
| 切換投打 | 歷年表格立即切換；目前分頁若有逐年內容，**發一次請求** |
| 跨過 768px | 歷年表格立即切換；目前分頁若有逐年內容，**發一次請求**。保留年份與篩選 |
| 點逐球影片 | **發請求**查詢影片來源 |

### 6.6 避免閃過「載入中」

需要等待網路時：

1. **舊內容留在原位**，新內容到了才一次換掉。換年份時不會先變空白。
2. 沒有舊內容可留時（例如預載還沒完成就點了分頁），標題與篩選列照常顯示，內容區保留高度，避免版面跳動。
3. 超過 **300 毫秒**還沒到，才顯示載入中。一般連線下，這些小檔案會在這之前完成。

### 6.7 狀態

| 狀態 | 範圍 | 寫入網址 |
|---|---|---|
| 分頁 | 整個球員頁 | `?tab=` |
| 角色 | 整個球員頁 | `?role=`，主要角色時省略 |
| 裝置 | 整個網站，768px 為界 | 否 |
| 年份、層級、左右、數據 | 各區塊獨立 | 否 |

- `core/state.js` 保存分頁、角色、裝置並發出變更通知。其他模組不自行判斷螢幕寬度，也不自行讀寫網址。
- 層級與左右篩選共用一個做法：內容元素帶 `data-level`、`data-side`，由 `filter-bar` 決定顯示哪些。
- 網址帶 `?tab=` 或 `?role=` 時，首次顯示就要是該分頁、該角色，不可先閃過預設內容。

### 6.8 快取

正式站的快取時間為 10 分鐘，部署後可能短暫新舊混用。所有靜態檔與片段網址加上 `?v=<build 版本>`；ES modules 之間的引用由 build 產生的 import map 加上版本。不支援 import map 的瀏覽器仍會載入沒有版本的同一個檔案。

---

## 7. 欄位定義

### 7.1 型別 `fields/types.py`

型別決定格式、對齊、缺值與顯示用的零件。沿用 `filters.py` 的 `floatformat`、`pct_fmt`，不另寫捨入。

| 型別 | 範例 | 型別 | 範例 |
|---|---|---|---|
| `COUNT` | `128` | `YEAR` | `2026` |
| `RATE1`、`RATE2`、`RATE3` | `9.5`、`3.14`、`0.285` | `LEVEL`、`PITCH`、`HOME_AWAY` | 用 `tag` 顯示 |
| `PERCENT` | `24.6%` | `TEXT` | `NYY` |

### 7.2 指標 `fields/metrics.py`

```python
Metric("pitching.whip", "WHIP", RATE2,
       tip="每局被上壘率", formula=r"\mathrm{\frac{H+BB}{IP}}")
```

- 代號格式為 `<範圍>.<名稱>`，不可重複；標籤可以重複。例如 `HB` 是觸身球也是水平位移，分為 `pitching.hbp` 與 `pitch.hb`。
- 投手與打者意義不同的同名數據要分開，例如 `batting.avg` 與 `pitching.avg`。
- `Metric` 是名稱、說明、公式的唯一來源，供表格、卡片、tooltip、走勢圖選單使用，之後的說明文檔也由它產生。

### 7.3 表格 `fields/tables.py`

桌機與手機**各列自己的欄位**，引用同一批指標：

```python
Table("season_batting",
    lead=["row.year", "row.level", "row.team"],
    desktop=["batting.gp", "batting.pa", "batting.ab", "batting.runs", ...],
    mobile=Matrix(
        main=["batting.avg", "batting.obp", "batting.slg", "batting.ops"],
        detail=[
            ["batting.gp", "batting.ab", "batting.pa", "batting.runs", "batting.hits"],
            ["batting.doubles", "batting.triples", "batting.hr", "batting.rbi", "batting.bb"],
            ["batting.so", "batting.hbp", "batting.sb", "batting.cs", "batting.gdp"],
        ],
    ))
```

分開列的原因：兩邊的順序與分組不同，而且手機有桌機沒有的欄位，例如上例的 `hbp`、`gdp`。

- 某張表需要不同顯示時，用 `Col("pitching.strike_pct", type=RATE3)` 覆寫 `type`、`label`、`tip`、`missing`。比賽紀錄的計數缺值顯示 `0`，就用 `missing="0"`。
- 手機有兩種排法：`Matrix`（一欄一年度，適合跨年比較）與 `Rows`（一列一筆，適合比賽這類筆數很多的資料）。
- 列資料是扁平 dict，鍵是代號的最後一段；不同時用 `Col(key=...)` 指定。
- 引用未定義的代號時，build 直接失敗。

### 7.4 走勢圖與逐球紀錄

- `graph/season_trend.py` 只輸出指標的 key 與數值，移除 `label` 與 `*_TREND_STAT_OPTIONS`。選單名稱、單位、小數位數由 `metrics.py` 提供。
- 逐球紀錄與走勢圖在前端畫，所需的欄位定義由 build 輸出成 JSON。JS 不保留自己的標題與格式表。

### 7.5 名稱統一

| 現在 | 統一為 |
|---|---|
| `Avg EV`、`Exit Velocity` | `Avg EV` |
| `SwSp%`、`SweetSpot%` | `SwSp%` |
| `Hard-Hit%`、`HardHit%` | `Hard-Hit%` |
| `PutAway%`、`Put Away%` | `PutAway%` |
| `GIDP`、`GDP` | `GIDP` |
| `W-L`、`W/L` | `W-L` |

`SO`／`K`、`HBP`／`HB`、`O-Swing%`／`Chase%` 是各處刻意不同的慣用寫法，用 `label` 覆寫保留現狀。

### 7.6 列的類型 `views/rows.py`

| 類型 | 說明 |
|---|---|
| `NORMAL` | 一般資料列 |
| `SEASON` | 年度列；同年多隊時為合計，並帶有 `DETAIL` 子列 |
| `DETAIL` | 年度下的單隊明細 |
| `TOTAL` | 跨層級合計列，排在該年度最後 |

備援值（如 wRC+ 取 API 值或自算值）、`W-L` 組合字串與排序都在這裡完成，樣板只收到最終值。

---

## 8. 零件

判斷標準：會因為同一個理由一起修改的，才是同一個零件。只出現一次又沒有獨立行為的內容，留在頁面。

分成兩層，用一個問題判斷：**換一份資料，能不能用在完全不同的功能上？** 能就是基礎零件（一種外觀），不能就是複合零件（一個功能）。是否含棒球知識、是否由其他零件組成，都不是判斷依據。

### 8.1 基礎零件（一種外觀）

| 零件 | 負責 | 取代 |
|---|---|---|
| `section` | 標題＋面板的外框 | `.data-table-section`、`.m-data-sec`、`.chart-wrap`、`.m-card`、`.bio-card` |
| `tag` | 小標籤與各種變體 | `.level-tag`、`.multi-tag`、`.badge`、`.pos-tag`、`.ha-tag`、`.pitch-tag`、`.pa-event-tag`、`.mc-badge`、`.status-pill` |
| `stat-strip` | 一排「數值＋標籤」 | `.hs-item`、`.m-hero-stat`、`.ms-item`、`.m-bio-stat`、`.stat-box` |
| `stat-table` | 桌機表格：表頭、對齊、年度展開 | 手寫的 `.data-table`、`table-align.js`、`stats-table.js` |
| `status` | 沒有資料、載入中、載入失敗 | 約 11 種空狀態 |
| `filter-bar` | 下拉選單列、連動選項、依屬性篩選 | `filters.js` 與各呼叫端、`.log-filter-bar`、`.m-filter-bar` |
| `tabs` | 分頁導覽：一份 HTML，桌機在上方，手機在底部 | `tabs.js`、`m-tabs.js`、`m_bottom_nav.j2` |
| `collapse` | 展開收合，包含箭頭狀態 | `toggleCollapseGroup` 與各呼叫端、`m-bio.js` |
| `tooltip` | 表頭說明：文字、公式、對照表、好球帶圖 | `stats-tooltip.js`、`katex-lazy.js` |
| `avatar` | 頭像與兩段式備援 | 三套頭像樣式、`avatar-fallback.js` |

手機的數據表格與面板是手機專用零件，放在 `src/mobile/components/`，見 `docs/frontend_components.md` 第 4 節。

### 8.2 複合零件（一個功能）

| 零件 | 負責 | 取代 |
|---|---|---|
| `block` | 區塊外框：標題、篩選、載入、空狀態（第 5、6 節） | 各分頁重複的年份與層級容器 |
| `role-switch` | 投打切換按鈕 | `role_toggle.j2`、`role-toggle.js`、`role_alt_views.j2` |
| `pitch-log` | 桌機的逐球紀錄：載入、表格 | `pitch-log.js`、`m-pitch-log.js` |
| `pitch-video` | 查詢逐球影片網址，以及桌機的影片視窗 | 同上 |
| `pitch-mix` | 各球數配球比例：桌機表格、手機色條 | `usage_by_count_table`、`usage_by_count_cards` |
| `charts` | 各張圖與共用工具（第 10 節） | `charts.js`、`m-charts.js`、`pitcher-charts.js`、`pitch-plinko.js` |
| `player-card` | 列表頁球員卡片與排序 | `index.j2`、`retired.j2` 的重複段落、`index-sort.js` |
| `player-search` | 搜尋框與手機搜尋模式 | `search_box.j2`、`player-search.js` |
| `menu` | 網站選單 | `nav.js` 與 `base.j2` 內的選單 |

### 8.3 共同約定

- 每個零件一個資料夾，內含同名的 `.j2`、`.css`、`.js`；用不到的檔案不建立。
- 根元素帶 `data-component="<名稱>"`。JS 匯出 `mount(root)`，回傳清理函式。
- `mount.js` 依名稱動態載入模組，對同一元素重複呼叫時只啟動一次。
- 不使用固定 `id`；需要 `aria-controls` 等關聯時，由 `mount.js` 產生。
- 不使用 inline `onclick`，不掛全域函式。
- 零件之間不直接呼叫，透過 `state.js` 或向上冒泡的自訂事件溝通。

---

## 9. CSS

### 9.1 固定優先順序

```css
@layer tokens, base, legacy, basic, composite, pages, states;
```

- `assets.py` 依資料夾把每個檔案包進對應的 layer。`pages` 是 `styles/pages.css`，`states` 是 `styles/states.css`。
- 未放進 layer 的樣式優先權最高，所以搬遷期間**所有舊 CSS 必須整包放進 `legacy`**，否則會蓋過新零件。搬遷完成後刪除這一層。
- `base.j2` 行內注入的球種顏色也要納入：先放 `legacy`，搬 `tag` 時移到 `basic`。

### 9.2 撰寫規則

1. class 以零件名稱開頭：`.stat-table`、`.stat-table__cell`、`.stat-table--compact`。
2. 一個零件的 class 只能在它自己的檔案中定義。
3. 零件裡面怎麼排，寫在零件；零件之間怎麼排（欄數、順序、間距），寫在 `styles/pages.css`，因為位置取決於旁邊有什麼，零件自己不知道。外層不能改變零件的外觀，需要不同外觀時，在零件內新增變體。
4. 手機差異寫在 `src/mobile/`（由 build 統一包上 media query），不使用 `.page-mobile .xxx` 這類從外層覆蓋的寫法。
5. 色碼只出現在 `tokens.css`；球種顏色只來自 `constants.py`。
6. 不使用 `!important`，樣板不寫行內樣式。由資料決定的寬度等數值以 CSS 變數傳入。

---

## 10. 圖表

圖表資料照現在的方式產生與存放：Plinko 與位移讀 `season_stats` 內的 Statcast 資料，走勢圖由 `graph/season_trend.py` 在 build 時計算。本次只改輸出位置（每年一個 JSON）與前端畫法的組織。

- 外框由 `block` 處理：標題、篩選、載入、空狀態、重試。圖表只負責畫。
- JSON 依層級分組，每層以圖表名稱為鍵。鍵不存在代表該角色沒有這張圖；值為 `null` 代表有圖但沒有資料。
- 每張圖一支檔案 `components/composite/charts/<name>.js`，只實作一個函式：

```js
export function render(el, data, { width, compact }) {
  // 畫法不限：SVG、Canvas 或外部套件
  return () => { /* 清理 */ };
}
```

- 分頁打開時才畫，而且只畫目前選取的年份與層級。資料已預載，不需要等待網路。
- `compact` 代表手機尺寸，由每張圖自行決定呈現方式。
- `charts/kit/` 提供座標軸、圖例、提示框；球種顏色與數字格式不限圖表使用，在 `core/pitch-types.js` 與 `core/format.js`。這些是工具箱，不強制使用。
- 外部套件由需要它的圖自行動態載入。

---

## 11. 檔案架構

### 11.1 `src/`

```
src/
├── pages/
│   ├── base.j2                 全站外殼：head、header、footer
│   ├── list.j2                 球員列表頁，現役與退役共用
│   ├── 404.j2
│   └── player/
│       ├── page.j2             hero、分頁導覽、依登記表輸出區塊
│       └── blocks/             <key>.j2 或 <key>.desktop.j2＋<key>.mobile.j2
├── components/
│   ├── basic/<名稱>/           見 8.1
│   └── composite/<名稱>/       見 8.2
├── mobile/                     手機外觀與手機專用零件，見 docs/frontend_components.md 第 4 節
├── core/
│   ├── main.js                 入口：初始化狀態、啟動零件
│   ├── mount.js                依 data-component 啟動零件
│   ├── state.js                分頁、角色、裝置狀態與網址
│   ├── net.js                  下載：抓檔案與 JSON、載入外部套件
│   ├── idle.js                 等待瀏覽器閒置（6.4 第 2 階段）
│   ├── format.js               數值轉成顯示文字
│   ├── pitch-types.js          球種代碼查名稱與顏色
│   └── dom.js                  escapeHtml、讀取內嵌 JSON
├── styles/
│   ├── tokens.css              顏色、間距、字級、圓角變數
│   ├── base.css                reset、body、捲軸、標題、連結
│   ├── layout.css              容器、header、footer、404 訊息
│   ├── pages.css               零件在頁面上的位置
│   └── states.css              [hidden] 等必須壓過零件的狀態
├── assets/                     logo、favicon
└── data/roster.json            不動
```

### 11.2 `site_builder/render/`

```
render/
├── site.py                     build_static_site：讀 DB、產生頁面、寫檔
├── tabs.py                     分頁與區塊登記表
├── parts.py                    依登記表輸出 template、片段、圖表 JSON
├── groups.py                   球員群組的文案與 SEO，目前只有台灣
├── assets.py                   合併 CSS、輸出 JS、版本與 import map
├── fields/                     types.py、metrics.py、tables.py
├── views/
│   ├── role_data.py            RoleData 與角色分組
│   ├── rows.py                 列的組成
│   ├── statcast.py             逐年逐層級資料與合計
│   ├── blocks.py               各區塊的 view 函式
│   └── listing.py              列表頁
└── urls.py  env.py  filters.py  seo.py  pitch_log.py
```

`pages.py` 拆完後刪除。

### 11.3 舊檔案去向

| 現在 | 之後 |
|---|---|
| `templates/base.j2`、`404.j2` | `pages/` |
| `templates/index.j2`、`retired.j2` | `pages/list.j2`、`player-card` |
| `templates/player_detail.j2`、`mobile/m_player_detail.j2` | `pages/player/page.j2` |
| `templates/tabs/*`、`mobile/sections/*` | `tables.py`、`pages/player/blocks/`、零件 |
| `templates/macros/*`、`partials/*` | 各零件、`parts.py` |
| `css/base.css`、`layout.css` | `styles/`、`menu` |
| 其餘 `css/*` | 各零件 |
| `js/util.js` | `core/dom.js`、`charts/kit/`、`filter-bar`、`collapse` |
| 其餘 `js/*` | 各零件（第 8 節） |
| `js/mobile/m-accordion.js` | 刪除，沒有樣板使用 |
| `render/pages.py` | `site.py`、`parts.py`、`views/`、`assets.py` |

一併刪除找不到使用處的 CSS：`.adv-definitions`、`.def-*`、`.year-selector`、`.year-btn*`、`.year-label`、`.year-note`、`.status-dot`、`.header-nav`、`.card-year-tag`、`.stat-value-sm`、`.td-league`、`.ng-update-info`、`.pitch-chart-title`。

---

## 12. 擴充方式

本次不實作，用來確認架構容得下。

| 要加的東西 | 需要做的事 | 不需要動的地方 |
|---|---|---|
| 進階數據表 | `metrics.py` 補指標、`tables.py` 一張表、`tabs.py` 一行 `Block` | 樣板、CSS、JS |
| 現有表格加一欄 | `metrics.py` 補指標，在 `tables.py` 的桌機、手機清單各加一項 | 同上 |
| 數據圖表 | 一支資料整理、`charts/` 一支 `render`、登記到 `Block.charts` | 篩選、載入、空狀態 |
| 球員頁分頁 | `tabs.py` 一個 `Tab` | 桌機與手機導覽、切換 JS |
| 計算說明文檔 | 一個頁面，內容讀 `metrics.py`；選單或 footer 加連結 | 欄位說明不用重寫 |
| 其他國家 | `groups.py` 一筆、名冊；列表頁與選單依群組產生 | 球員頁、數據計算、零件 |
| 一週出賽報告 | 一個頁面與它的 `views/`，路徑用 `data/parts/recents/…` | 表格、圖表、載入器、零件 |
| 客製手機版面 | 該區塊的 `.mobile.j2` 與零件的手機樣式 | 桌機、資料、載入 |

---

## 13. 給 agent 的規則

### 13.1 零件目錄

新增 `docs/frontend_components.md`，以「我要做什麼 → 用哪個零件 → 怎麼呼叫」列出所有零件與 `core/` 函式。前端的定位等同 `docs/functions_list.md`。

### 13.2 加入 `CLAUDE.md` 的規則

1. 新增前端零件、macro 或 JS 函式前，先查 `docs/frontend_components.md`。已有相近的零件時，加變體，不另做一個。
2. 新增或修改零件時，同步更新 `docs/frontend_components.md`。
3. 分頁內容只能透過 `render/tabs.py` 的 `Block` 加入，不可在樣板直接 include，也不可自行 `fetch` 片段。逐年內容的最新一年由 `block` 零件在閒置時預載；閒置一律用 `core/idle.js` 的 `whenIdle()`，不另做佇列或排程。
4. 欄位名稱、說明、公式只寫在 `fields/metrics.py`。
5. 樣板不做排序、合併、備援值判斷，寫在 `render/views/`。
6. 裝置、分頁、角色的判斷只能透過 `core/state.js`。

---

## 14. 搬遷步驟

每一步結束時網站都能正常建置，並刪除被取代的舊程式碼。`site_builder/` 的函式有增減時，同一步更新 `docs/functions_list.md`。`promo/capture/scenes.py` 依賴現有的 id 與 class，相關頁面搬遷時同步修改。

| 步驟 | 內容 | 完成條件 |
|---|---|---|
| 1. 比對工具 | 建立新舊 `dist` 的比對工具（14.1） | 同一資料庫建置兩次，比對無差異 |
| 2. 底層與規則 | `styles/`、`assets.py`、`fields/`、`groups.py`、零件目錄、`CLAUDE.md` 規則；舊 CSS 放進 `legacy` | 網站外觀不變 |
| 3. 登記表與載入器 | `core/`（含閒置預載）、`tabs.py`、`parts.py`、`views/`；`block`、`section`、`status`、`tabs`、`role-switch`；hero 與球員資料（`tag`、`stat-strip`、`avatar`） | 頁面同時只有一種裝置的 DOM；雙角色與 `?tab=`、`?role=` 正常 |
| 4. 守備 | `stat-table`、`stat-cards`、`tooltip` | 比對一致 |
| 5. 比賽紀錄 | `filter-bar`、`collapse`、`pitch-log`；每年一檔 | 比對一致；主頁不含比賽紀錄 |
| 6. 基礎與進階 | 年度展開、`pitch-card`、`pitch-mix` | 比對一致 |
| 7. 圖表 | `charts` 與 `kit/`；每年一個 JSON | 圖表資料與舊值相同 |
| 8. 列表頁與收尾 | `list.j2`、`player-card`、`player-search`、`menu`；刪除 `pages.py`、舊資料夾與 `legacy` 層 | 比對一致；舊檔案全部移除；更新 `CLAUDE.md` 檔案架構 |

- **步驟 3 的過渡**：還沒搬的分頁，先把舊的桌機與手機樣板登記成該分頁唯一的區塊，由新載入器擇一掛上。舊 JS 靠固定 `id` 找元素，所以同一時間只能掛一種版面與一個角色，換掛後沿用現有的 `player-role-change` 事件重新初始化。這樣從步驟 3 起就沒有兩份 DOM。
- **守備排最前**：它沒有篩選與展開，用來驗證欄位定義與零件。比賽紀錄同時涉及片段、角色、年份與展開，是風險最高的部分，接著驗證。

### 14.1 比對方式

- **數值**：從新舊 `dist` 取出「球員、角色、裝置、區塊、年份、列、欄位、值」逐一比對。新版要一併讀取 `<template>` 與片段檔。1.3 列出的差異以對照表排除，不可直接忽略。
- **畫面**：以桌機 1280px 與手機 390px 截圖比對下列球員。

| 球員 | 代表的情況 |
|---|---|
| 678906 鄧愷威 | 投手，球種分析最大 |
| 691907 鄭宗哲 | 打者 |
| 644374 張育成 | 雙角色，目前最大的頁面 |
| 425426 王建民 | 雙角色，歷年表格最大 |
| 842537 林珺希 | 現役，沒有出賽與 Statcast |
| 455140 黃俊中 | 退役，沒有出賽與 Statcast |

### 14.2 整體驗收

- 所有球員頁的主頁 HTML 小於 1 MB（現在 39 頁超過）。
- 打開球員頁後，DOM 內沒有另一種裝置的內容，也沒有未選取年份的比賽紀錄、球種分析與圖表。
- 打開球員頁、等預載完成後切斷網路，每個分頁的最新一年都能正常顯示。
- 以瀏覽器的 Fast 4G 模擬換年份，看不到「載入中」。
- 比對工具在 1.3 以外沒有任何差異。

---

## 15. 由實作者決定

- `RoleData` 的欄位命名，以及 `views/` 內部函式的切分。
- 片段與 `<template>` 的 HTML 壓縮方式。
- 比對工具的實作。放在 `scripts/`，與 `tests/` 一樣只留在本機。
- build 版本字串的來源。
