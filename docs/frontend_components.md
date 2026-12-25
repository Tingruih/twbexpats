# 前端零件目錄

新增前端零件、macro 或 JS 函式前先查這裡；已有相近的零件時加變體，不另做一個。架構與設計理由見 `docs/frontend-refract.md`。

手機外觀與手機專用零件都在 `src/mobile/`，見第 4 節。

## 1. 我要做什麼

| 需求 | 做法 |
|---|---|
| 調整分頁順序，或把區塊移到別的分頁 | 改 `render/tabs.py` 的 `TABS` |
| 調整區塊在頁面上的欄數、間距，或只在某種裝置改變順序 | 桌機改 `styles/pages.css`，手機改 `mobile/pages.css`，以 `data-panel`、`data-block` 選取 |
| 新增一個表格區塊 | `fields/metrics.py`（新指標）→ `fields/tables.py`（欄位清單）→ `views/blocks.py`（資料）→ `tabs.py` 登記 `Block(table=...)`。不需要寫樣板 |
| 表格多一欄 | `fields/tables.py` 該表的欄位清單，手機另改 `Matrix` 或 `Rows` |
| 改某個零件的手機外觀 | `mobile/components/<同名>/<同名>.css`；沒有就新增，不在共用零件裡寫 media query |
| 改欄位名稱、說明、公式 | 只改 `fields/metrics.py` |
| 新增需要專屬版面的區塊 | 加 `pages/player/blocks/<key>.j2`（共用）或 `<key>.desktop.j2` ＋ `<key>.mobile.j2` |
| 內容很多、想每年另外載入 | `Block(split=Split.YEAR)`，view 回傳 `{年份: YearPart}` |
| 新增圖表 | `tabs.py` 的 `CHARTS` 加一筆，`components/composite/charts/<名稱>.js` 匯出 `render`，見第 5 節 |
| 在其他頁面使用區塊 | 在該頁自己的登記表使用 `Block`，以 `PartRenderer(env, out_dir, owner, template_dir)` 渲染。目前逐年內容的篩選列依投手／打者角色產生，其他頁面只能用不分檔的區塊 |
| 只客製某張表格的一種裝置 | 保留 `table`，加 `pages/player/blocks/<key>.mobile.j2`（或 `.desktop.j2`），另一種裝置照用表格 |
| 新增其他國家的球員 | `render/groups.py` 加一個 `Group`（選單會自動出現），但 `site.py` 的列表頁、sitemap 與 `seo.py` 的名稱仍是台灣專用，名冊也只有一份，要一起改 |

## 2. 基礎零件 `components/basic/`

是「一種外觀」：換一份資料，就能用在完全不同的功能上。例如 `tag` 可以放層級、球種或球員狀態。樣板用法：`{% import 'components/basic/<名稱>/<名稱>.j2' as x %}`。

| 零件 | 用途 | 呼叫方式 |
|---|---|---|
| `section` | 面板外框 | class：`section`、`section__title`、`section__body`、`section__stack`＋`section__part`（面板內多個小節）。變體寫在 `Block.frame`，只管外觀：`card`、`tinted`、`chart`、`title-on-mobile`（標題只在手機顯示）。手機上 `card` 是有標題列的卡片，其他區塊不加外框 |
| `button` | 按鈕 | class：`button`、`button--primary`、`button--large`、`button--wide` |
| `status` | 沒有資料、載入中、載入失敗 | `status(text, variant='')`，variant `inline` 用在小卡片；JS：`createStatus(text, {compact, onRetry})`；超過 `LOADING_DELAY` 才顯示載入中 |
| `tag` | 小標籤 | `tag(text, variant='')`、`pitch(type, name)` 球種、`value(field, values, compact=false)` 依欄位型別選擇標籤或文字；`compact=true` 時勝敗顯示成中文 |
| `tooltip` | 表頭說明、公式、對照表 | 元素加 `attrs(field, legend=none)`，外層加 `data-component="tooltip"`；示意圖用 `data-diagram` |
| `avatar` | 頭像，失敗時換備用圖、再換文字 | `avatar(urls, name, initial, variant='', eager=false)` |
| `facts` | 名稱與內容的對照清單 | `facts([(名稱, 內容)])` |
| `timeline` | 時間軸；手機先顯示三筆 | `timeline([{date, type, description}])` |
| `stat-strip` | 一排「數值＋標籤」 | `strip(fields, values, variant='', note=none, hint='')`，variant `boxed`、`card` |
| `stat-table` | 桌機數據表，含展開明細 | `render(spec, rows, legend=none)`；自己組表格時以 `{% call x.frame(components='', variant='') %}` 包住（捲動容器與 `<table>`），內容用 `th(field)`、`head(spec)`、`cells(spec, row, arrow=false)` |
| `collapse` | 展開收合 | `data-component="collapse"`，每組 `data-collapse-item`，內含 `data-collapse-trigger` 與 `data-collapse-content`。展開時送出 `collapse-open`；手機的展開高度有動畫 |
| `filter-bar` | 下拉選單列 | `filter_bar([{name, label, options}])`，選擇改變時送出 `filter-change`（detail `{name}`）；JS：`readFilters(root)`、`setOptions(root, name, options)`（只保留使用者親手選的值，否則選第一個）、`applyFilters(container, {level, side})` |
| `tabs` | 分頁導覽，桌機在上、手機在底部 | `visibility(tab_keys)` 放在 head，`nav(tabs)`；面板為 `<div data-panel="key">`，排版在 `styles/pages.css` 與 `mobile/pages.css` |

## 3. 複合零件 `components/composite/`

是「一個功能」：只為某個功能存在，換成別種資料就不能用。例如 `player-card` 固定要有頭像、姓名與守位。

| 零件 | 用途 | 呼叫方式 |
|---|---|---|
| `block` | 區塊外框：掛載、換年份、換裝置、載入狀態 | 由 `render/parts.py` 輸出，不直接呼叫 |
| `player-hero` | 球員頁摘要 | `player_hero(hero, strips)` |
| `role-switch` | 投打切換；標示 `data-role` 的內容只在該角色顯示 | `role_switch([{role, label, hand}])` |
| `next-game` | 下一場比賽 | `next_game(game)` |
| `pitch-mix` | 桌機的各球數配球比例表 | `as_table(usage, field, legend=none)` |
| `pitch-log` | 桌機展開比賽時載入逐球紀錄 | 比賽清單加 `data-component="collapse pitch-log"`，每場放 `<div class="pitch-log" data-src="網址">` |
| `pitch-video` | 查詢逐球影片網址，以及桌機的影片視窗 | JS：`videoAttributes(pitch)` 是播放按鈕的 `data-*` 屬性，沒有影片時是空字串；`findVideo(button.dataset)` 回傳網址，沒有影片時是 `null`；`openVideo(button.dataset)` 打開桌機視窗 |
| `charts` | 圖表外框與繪製 | `charts(items)`；收到 `charts-update` 時畫圖 |
| `player-card` | 列表頁卡片、排序與姓名篩選 | `player_card(card, strips, url, order)`、`grid(cards, strips, page_url, empty)`、`sort_buttons()` |
| `player-search` | 姓名搜尋框 | `{% call search_bar(variant='') %}左側內容{% endcall %}`，輸入時送出 `player-search`（detail `{query}`） |
| `menu` | 網站選單：桌機是 header 的連結，手機由 header 往下展開（同一份 HTML，開關用瀏覽器的 popover，JS 只在換成桌機版面時關閉它） | `menu(groups, active, page_url, updated)` |

## 4. 手機 `mobile/`

手機的所有外觀都在這裡，其他資料夾的 CSS 只寫桌機與共用樣式。build 把 `mobile/` 的 CSS 統一包進 `@layer mobile` 與 `max-width: 768px`，檔案裡不必寫 media query；這一層在 `pages` 之後，蓋過桌機樣式不需要提高權重。

| 位置 | 內容 |
|---|---|
| `tokens.css` | 對齊線（`--gutter`、`--value-start`）、五種字級、間距、動畫曲線 |
| `shell.css` | header、footer、頁面左右邊界 |
| `pages.css` | 零件在手機頁面上的位置 |
| `components/<與共用零件同名>/` | 該零件的手機外觀，只有 CSS；`pitch-mix` 另有手機版的 macro |
| `components/<其他名稱>/` | 手機專用零件 |

手機專用零件：

| 零件 | 用途 | 呼叫方式 |
|---|---|---|
| `stat-matrix` | 翻轉表：一列一項數據，一欄一個年度或球種。點一列看走勢與說明（一次只展開一列），點「N隊」展開該年各隊 | `render(spec, columns, timeline=false)`，`spec.mobile` 為 `Matrix`；年度資料先經過 `views/rows.py::timeline` |
| `stat-rows` | 逐筆清單：筆數很多時用（比賽、守備），一列一筆 | `render(spec, rows, sheet=false)`，`spec.mobile` 為 `Rows`；`sheet=true` 時點一列改為打開 `pitch-sheet` |
| `pitch-sheet` | 單場比賽面板：該場數據、依打席分組的逐球紀錄、進壘位置；影片直接進全螢幕播放（`player.js`） | 由 `stat-rows` 的 `sheet=true` 掛上 |
| `sheet` | 底部面板的外觀與拖曳關閉 | `data-component="sheet"` 加在 `popover` 元素上；內容可以捲動時，標題列加 `data-sheet-handle`，只有那裡能拖 |
| `pitch-mix` | 各球數配球比例的色條 | `as_bars(usage, label='type')`，從 `mobile/components/pitch-mix/pitch-mix.j2` 引用 |

版面規則：

- 內容短的區塊（`Block.frame` 為 `card`）、球員摘要與列表頁的控制列放在有外框的卡片裡。數據表格、逐筆清單與圖表需要寬度，不加外框；區塊之間以橫跨螢幕的分隔帶隔開，區塊內的小節以細線隔開（`mobile/pages.css`、`section.css`）。
- 文字與數字對齊 `--gutter`、`--value-start`、右側 `--gutter` 三條線，分隔線由 `--gutter` 畫到螢幕右緣。
- 不靠左右滑動才看得到內容。欄位放不下時，改成往下排、展開或放進底部面板；只有 `stat-matrix` 第四欄以後的年度或球種可以左右滑，並標出還有幾欄。
- 數據表的亮度表示「這是什麼」，不表示哪項數據比較重要：數字亮白，項目名稱、較舊年度、`%` 依序變暗，缺值最暗。展開中的列用底色（`--row-open`）表示，不靠亮度。
- 動畫只回應使用者的操作，並尊重 `prefers-reduced-motion`。
- 引用方向是 `pages` → `mobile/components` → `components` → `core`，共用零件不引用 `mobile/`。

## 5. 圖表

每張圖一支 `components/composite/charts/<名稱>.js`：

- `render(el, data, {width, compact, field})`：畫進 `el`，回傳清理函式。`compact` 為手機尺寸，`field` 是「數據」選單選到的欄位定義。
- `loadLibrary()`（選用）：需要外部套件時匯出，`charts.js` 會在閒置時先載入。

圖表專用的工具在 `charts/kit/`，新圖表不要重寫；數字格式與球種名稱、顏色不限圖表使用，在 `core/`（第 6 節）：

| 檔案 | 函式 |
|---|---|
| `tooltip.js` | `attachTooltip(root, selector, content)`：跟著游標的提示框 |
| `legend.js` | `legend(items, {upper})`：圖例 HTML |
| `axis.js` | `ticks(min, max, step)`、`gridLine(...)`、`label(x, y, text, kind)`：SVG 座標軸，`label` 會轉義文字 |

## 6. `core/` 函式

只放兩個以上零件會用到的工具；只有一個零件用的，放在那個零件裡。

| 檔案 | 函式 | 用途 |
|---|---|---|
| `state.js` | `state.tab`／`.role`／`.layout`、`setTab(tab)`、`setRole(role)`、`onChange(listener)`、`isActive(el)`、`inRole(el)` | 分頁、角色、裝置的唯一來源；只有它讀寫網址與判斷螢幕寬度 |
| `boot.js` | 無匯出 | 內嵌在 head，繪製前設定初始狀態 |
| `mount.js` | `mountAll(container)`、`preload(container)`、`reloadPage()` | 啟動 `data-component` 的零件；動態插入內容後要呼叫 `mountAll`，回傳是否全部成功。模組下載失敗時，重試只能用 `reloadPage`（瀏覽器會記住失敗的模組） |
| `idle.js` | `whenIdle()` | 等頁面載入完成且瀏覽器閒置。預載前先 `await` 它，不另做佇列：檔案小，而且同一網址只抓一次。目前用於 `block`（最新一年）與 `tooltip`（KaTeX） |
| `net.js` | `fetchJson(url)`、`fetchOnce(url, parse)`、`loadScript(src, integrity)`、`loadStylesheet(href, integrity)` | 所有下載都用它：同一網址只下載一次，失敗可重試 |
| `dom.js` | `escapeHtml(value)`、`readJson(name, root)` | 轉義文字、讀取內嵌的 JSON |
| `format.js` | `formatValue(field, value)`、`formatPercent(value, decimals=1)` | 數值轉成顯示文字，缺值一律 `-` |
| `pitch-types.js` | `pitchName(code)`、`pitchColor(code)`、`pitchInfo(code)`、`pitchClass(code)` | 球種代碼查中英文名稱、顏色與 class，來源是 `constants.py` 的 `PITCH_TYPES` |
| `pitch-fields.js` | `PITCH_FIELDS`、`pitchField(key)`、`ballCount(pitch)` | 逐球紀錄的欄位定義，來源是 `fields/tables.py` 的 `PITCH_LOG`；投球前的好壞球數 |
| `pitch-results.js` | `RESULT_ZH` | 每一球結果的中文 |
| `motion.js` | `slide(el, open)`、`reduceMotion()`、`GLIDE` | 展開收合的高度動畫（`el` 本身不可有上下內距），與是否要減少動態效果 |
| `popover.js` | `closeOnDesktop(popover)` | 換成桌機版面時關閉手機的 popover；裡面的影片在全螢幕播放時不關 |

## 7. 撰寫規則

- 每個零件一個資料夾，內含同名的 `.j2`、`.css`、`.js`，用不到的不建立。加入資料夾後 build 會自動收集，不必登記。
- 有行為的零件在元素上加 `data-component`，JS 匯出 `mount(root)`；想在閒置時先準備東西，另外匯出 `preload(root)`。零件不可知道自己在哪一頁，也不可用寫死的 id 找元素（`menu` 的 `site-menu` 是例外：每頁只有一個，瀏覽器的 `popovertarget` 必須用 id）。
- 零件之間以會冒泡的事件溝通：`collapse-open`、`filter-change`、`player-search`；`block` 對圖表送 `charts-update`（detail `{data, level, field, compact}`）。
- CSS class 以零件名稱開頭：`零件__部位`、`零件--變體`。每支 CSS 由 `render/assets.py` 依資料夾放進 `@layer`：`tokens`、`base`、`basic`、`composite`、`pages`、`mobile`、`states`，不需要 `!important`。
- 顏色只寫在 `styles/tokens.css`；手機分界是 768px，與 `core/state.js`、`core/boot.js` 一致。
- 資料放進 `innerHTML` 前一律經過 `escapeHtml`；內嵌 JSON 一律用 `tojson_safe`。
- 零件裡面怎麼排，寫在零件；零件之間怎麼排（欄數、順序、間距），寫在 `styles/pages.css`，手機寫在 `mobile/pages.css`。零件的根元素不設外距，也不假設外層是誰；內容要貼齊面板邊緣時，讀取面板提供的 `--bleed`（面板內距，沒有時當作 0）。
- `pages/` 只放樣板，負責組裝頁面內容，不放 CSS 與 JS。
- 畫面一出現就能操作的零件，要列入該頁樣板的 `preload_components`，否則剛載入時點了沒反應。只列零件本身；它 `import` 的檔案由 build 找出來一起預載。
