# 前端零件目錄

新增前端零件、macro 或 JS 函式前先查這裡；已有相近的零件時加變體，不另做一個。架構與設計理由見 `docs/frontend-refract.md`。

## 1. 我要做什麼

| 需求 | 做法 |
|---|---|
| 調整分頁順序，或把區塊移到別的分頁 | 改 `render/tabs.py` 的 `TABS` |
| 新增一個表格區塊 | `fields/metrics.py`（新指標）→ `fields/tables.py`（欄位清單）→ `views/blocks.py`（資料）→ `tabs.py` 登記 `Block(table=...)`。不需要寫樣板 |
| 表格多一欄 | `fields/tables.py` 該表的欄位清單，手機另改 `Cards` |
| 改欄位名稱、說明、公式 | 只改 `fields/metrics.py` |
| 新增需要專屬版面的區塊 | 加 `pages/player/blocks/<key>.j2`（共用）或 `<key>.desktop.j2` ＋ `<key>.mobile.j2` |
| 內容很多、想每年另外載入 | `Block(split=Split.YEAR)`，view 回傳 `{年份: YearPart}` |
| 新增圖表 | `tabs.py` 的 `CHARTS` 加一筆，`components/composite/charts/<名稱>.js` 匯出 `render`，見第 4 節 |
| 在其他頁面使用區塊 | 在該頁自己的登記表使用 `Block`，以 `PartRenderer(env, out_dir, owner, template_dir)` 渲染。目前逐年內容的篩選列依投手／打者角色產生，其他頁面只能用不分檔的區塊 |
| 只客製某張表格的一種裝置 | 保留 `table`，加 `pages/player/blocks/<key>.mobile.j2`（或 `.desktop.j2`），另一種裝置照用表格 |
| 新增其他國家的球員 | `render/groups.py` 加一個 `Group`（選單會自動出現），但 `site.py` 的列表頁、sitemap 與 `seo.py` 的名稱仍是台灣專用，名冊也只有一份，要一起改 |

## 2. 基礎零件 `components/basic/`

不含棒球知識。樣板用法：`{% import 'components/basic/<名稱>/<名稱>.j2' as x %}`。

| 零件 | 用途 | 呼叫方式 |
|---|---|---|
| `section` | 面板外框 | class：`section`、`section__title`、`section__body`、`section__stack`＋`section__part`（面板內多個小節）。變體寫在 `Block.frame`：`card`、`tinted`、`chart`、`title-on-mobile`、`last-on-mobile`、`split-on-mobile`、`inline-title-on-mobile`、`bare-on-mobile` |
| `button` | 按鈕 | class：`button`、`button--primary`、`button--large`、`button--wide` |
| `status` | 沒有資料、載入中、載入失敗 | `status(text, variant='')`，variant `inline` 用在小卡片；JS：`createStatus(text, {compact, onRetry})`；超過 `LOADING_DELAY` 才顯示載入中 |
| `tag` | 小標籤 | `tag(text, variant='')`、`pitch(type, name)` 球種、`value(field, values, compact=false)` 依欄位型別選擇標籤或文字 |
| `tooltip` | 表頭說明、公式、對照表 | 元素加 `attrs(field, legend=none)`，外層加 `data-component="tooltip"`；示意圖用 `data-diagram` |
| `avatar` | 頭像，失敗時換備用圖、再換文字 | `avatar(urls, name, initial, variant='', eager=false)` |
| `facts` | 名稱與內容的對照清單 | `facts([(名稱, 內容)])` |
| `timeline` | 時間軸；手機先顯示三筆 | `timeline([{date, type, description}])` |
| `stat-strip` | 一排「數值＋標籤」 | `strip(fields, values, variant='', note=none, hint='')`，variant `boxed`、`card` |
| `stat-table` | 桌機數據表，含展開明細 | `render(spec, rows, legend=none)`；自己組表格時用 `th(field)`、`head(spec)`、`cells(spec, row, arrow=false)` |
| `stat-cards` | 手機數據卡片 | `render(spec, rows)`；自己組卡片時用 `cells(fields, values)`、`numbers(cards, values)`、`note(fields, values)` |
| `collapse` | 展開收合 | `data-component="collapse"`，每組 `data-collapse-item`，內含 `data-collapse-trigger` 與 `data-collapse-content`。展開時送出 `collapse-open` |
| `filter-bar` | 下拉選單列 | `filter_bar([{name, label, options}])`，選擇改變時送出 `filter-change`（detail `{name}`）；JS：`readFilters(root)`、`setOptions(root, name, options)`、`applyFilters(container, {level, side})` |
| `tabs` | 分頁導覽，桌機在上、手機在底部 | `visibility(tab_keys)` 放在 head，`nav(tabs)`；面板為 `<div class="tabs__panel" data-panel="key">` |

## 3. 複合零件 `components/composite/`

| 零件 | 用途 | 呼叫方式 |
|---|---|---|
| `block` | 區塊外框：掛載、換年份、換裝置、載入狀態 | 由 `render/parts.py` 輸出，不直接呼叫 |
| `player-hero` | 球員頁摘要的樣式 | 樣板為 `pages/player/hero.j2` |
| `role-switch` | 投打切換；標示 `data-role` 的內容只在該角色顯示 | `role_switch([{role, label, hand}])` |
| `next-game` | 下一場比賽 | `next_game(game)` |
| `pitch-mix` | 各球數配球比例 | `as_table(usage, field, legend=none)`、`as_bars(usage, label='type')` |
| `pitch-card` | 手機球種卡 | `pitch_card(card, tables)` |
| `pitch-log` | 展開比賽時載入逐球紀錄與影片 | 比賽清單加 `data-component="collapse pitch-log"`，每場放 `<div class="pitch-log" data-src="網址">`；手機加 `pitch-log--card` |
| `charts` | 圖表外框與繪製 | `charts(items)`；收到 `charts-update` 時畫圖 |
| `player-card` | 列表頁卡片、排序與姓名篩選 | `player_card(card, strips, url, order)`、`grid(cards, strips, page_url, empty)`、`sort_buttons()` |
| `player-search` | 姓名搜尋框 | `{% call search_bar(variant='') %}左側內容{% endcall %}`，輸入時送出 `player-search`（detail `{query}`） |
| `menu` | 網站選單 | `menu(groups, active, page_url)` |

## 4. 圖表

每張圖一支 `components/composite/charts/<名稱>.js`：

- `render(el, data, {width, compact, field})`：畫進 `el`，回傳清理函式。`compact` 為手機尺寸，`field` 是「數據」選單選到的欄位定義。
- `loadLibrary()`（選用）：需要外部套件時匯出，`charts.js` 會在閒置時先載入。

共用工具 `charts/kit/`，新圖表不要重寫：

| 檔案 | 函式 |
|---|---|
| `pitches.js` | `pitchName(code)`、`pitchColor(code)`、`pitchInfo(code)`：球種名稱與顏色，來源是 `constants.py` |
| `format.js` | `formatValue(field, value)`、`formatPercent(value, decimals=1)`：缺值一律 `-` |
| `tooltip.js` | `attachTooltip(root, selector, content)`：跟著游標的提示框 |
| `legend.js` | `legend(items, {upper})`：圖例 HTML |
| `axis.js` | `ticks(min, max, step)`、`gridLine(...)`、`label(x, y, text, kind)`：SVG 座標軸，`label` 會轉義文字 |

## 5. `core/` 函式

| 檔案 | 函式 | 用途 |
|---|---|---|
| `state.js` | `state.tab`／`.role`／`.layout`、`setTab(tab)`、`setRole(role)`、`onChange(listener)`、`isActive(el)`、`inRole(el)` | 分頁、角色、裝置的唯一來源；只有它讀寫網址與判斷螢幕寬度 |
| `boot.js` | 無匯出 | 內嵌在 head，繪製前設定初始狀態 |
| `mount.js` | `mountAll(container)`、`preload(container)`、`reloadPage()` | 啟動 `data-component` 的零件；動態插入內容後要呼叫 `mountAll`，回傳是否全部成功。模組下載失敗時，重試只能用 `reloadPage`（瀏覽器會記住失敗的模組） |
| `idle.js` | `addIdleTask(STAGE.*, {pending, run})`、`refreshIdle()`、`whenIdle()` | 閒置預載的佇列，零件不可自行排程。唯一例外是 `pitch-log`：只預載捲進畫面的場次，限量並行 |
| `load-part.js` | `loadPart(block, config, {layout, year})`、`fetchJson(url)`、`fetchOnce(url, parse)` | 下載內容，同一網址只抓一次 |
| `dom.js` | `escapeHtml(value)`、`readJson(name, root)`、`once(url, start)`、`loadScript(src, integrity)`、`loadStylesheet(href, integrity)` | DOM 與下載工具；`once` 讓同一網址只下載一次、失敗可重試 |

## 6. 撰寫規則

- 每個零件一個資料夾，內含同名的 `.j2`、`.css`、`.js`，用不到的不建立。加入資料夾後 build 會自動收集，不必登記。
- 有行為的零件在元素上加 `data-component`，JS 匯出 `mount(root)`；想在閒置時先準備東西，另外匯出 `preload(root)`。零件不可知道自己在哪一頁，也不可用寫死的 id 找元素。
- 零件之間以會冒泡的事件溝通：`collapse-open`、`filter-change`、`player-search`；`block` 對圖表送 `charts-update`（detail `{data, level, field, compact}`）。
- CSS class 以零件名稱開頭：`零件__部位`、`零件--變體`。每支 CSS 由 `render/assets.py` 依資料夾放進 `@layer`：`tokens`、`base`、`basic`、`composite`、`states`，不需要 `!important`。
- 顏色只寫在 `styles/tokens.css`；手機分界是 768px，與 `core/state.js`、`core/boot.js` 一致。
- 資料放進 `innerHTML` 前一律經過 `escapeHtml`；內嵌 JSON 一律用 `tojson_safe`。
- `pages/` 只放樣板，不放 CSS 與 JS。
