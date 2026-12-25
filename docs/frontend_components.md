# 前端零件目錄

新增前端零件、macro 或 JS 函式前先查這裡；已有相近的零件時加變體，不另做一個。

檔案放哪裡、誰可以引用誰、兩種裝置怎麼寫，規則在 `src/CLAUDE.md`；架構的理由見 `docs/superpowers/specs/2026-12-25-frontend-file-structure-design.md`。

## 1. 我要做什麼

| 需求 | 做法 |
|---|---|
| 調整分頁順序，或把區塊移到別的分頁 | 改 `render/tabs.py` 的 `PLAYER_TABS` |
| 調整區塊在頁面上的欄數、間距，或只在某種裝置改變順序 | 改 `styles/layout/<頁>.css`，以 `data-panel`、`data-block` 選取 |
| 新增一個表格區塊 | `fields/metrics.py`（新指標）→ `fields/tables.py`（欄位清單）→ `views/blocks.py`（資料）→ `tabs.py` 登記 `Block(table=...)`。不需要寫樣板 |
| 表格多一欄 | `fields/tables.py` 該表的欄位清單，手機另改 `Matrix` 或 `Rows` |
| 改某個零件在一種裝置的外觀 | 該零件 CSS 裡的 `@media (--mobile)` 或 `@media (--desktop)` |
| 改欄位名稱、說明、公式 | 只改 `fields/metrics.py` |
| 新增需要專屬版面的區塊 | 加 `pages/player/blocks/<key>.j2`（共用）或 `<key>.desktop.j2` ＋ `<key>.mobile.j2` |
| 只客製某張表格的一種裝置 | 保留 `table`，加 `pages/player/blocks/<key>.mobile.j2`（或 `.desktop.j2`），另一種裝置照用表格 |
| 內容很多、想每年另外載入 | `Block(split=Split.YEAR)`，view 回傳 `{年份: YearPart}` |
| 逐年內容要能選數據或左右側 | `Filter.STAT` 配 `Block.stats`、`Filter.SIDE` 配 `Block.sides`，少一個 build 會失敗 |
| 新增圖表 | `tabs.py` 的 `CHARTS` 加一筆，`components/stats/charts/<名稱>.js` 匯出 `render`，見第 6 節 |
| 新增一種頁面 | `pages/<頁>/<頁>.j2`、`styles/layout/<頁>.css`、`render/pages/<頁>.py` 的 `build(site)`，再登記到 `render/pages/__init__.py` 的 `PAGES`；網址寫在 `render/urls.py` |
| 在其他頁面使用區塊與分頁 | 在 `tabs.py` 的 `PAGE_TABS` 登記該頁的分頁，以 `render_panels(PartRenderer(env, out_dir, '<頁>', owner), roles)` 產生；build 會一起檢查。專屬樣板放在 `pages/<頁>/blocks/`。`owner` 要加該頁的前綴（例如 `game-670076`），編號才不會與球員重複。`tabs` 與 `block` 目前還有球員頁專用的外框與報讀文字，要先改成參數 |
| 新增其他國家的球員 | `render/groups.py` 加一個 `Group`（選單會自動出現），但 `render/pages/` 與 `seo.py` 仍是台灣專用，名冊也只有一份，要一起改 |

## 2. `components/ui/`：與內容無關的外觀與互動

樣板用法：`{% import 'components/<組>/<名稱>/<名稱>.j2' as x %}`。

| 零件 | 用途 | 呼叫方式 |
|---|---|---|
| `avatar` | 頭像，失敗時換備用圖、再換文字 | `avatar(urls, name, initial, variant='', eager=false)`。手機的尺寸是變數 `--avatar`、`--portrait` |
| `button` | 按鈕 | class：`button`、`button--primary`、`button--large`、`button--wide`（手機整列寬） |
| `collapse` | 展開收合 | `data-component="collapse"`，每組 `data-collapse-item`，內含 `data-collapse-trigger` 與 `data-collapse-content`。展開時加上 `collapse--open` 並送出 `collapse-open`；手機的展開高度有動畫 |
| `facts` | 名稱與內容的對照清單 | `facts([(名稱, 內容)])` |
| `filter-bar` | 下拉選單列 | `filter_bar([{name, label, options}])`，選擇改變時送出 `filter-change`（detail `{name}`）；JS：`readFilters(root)`、`setOptions(root, name, options)`（只保留使用者親手選的值，否則選第一個）、`applyFilters(container, {level, side})` |
| `overlay-scroll` | 桌機橫向捲動的表格，滑鼠移入才出現捲軸 | class：`overlay-scroll` |
| `sheet` | 手機底部面板的外觀與拖曳關閉 | `data-component="sheet"` 加在 `popover` 元素上；內容可以捲動時，標題列加 `data-sheet-handle`，只有那裡能拖 |
| `status` | 沒有資料、載入中、載入失敗 | `status(text, variant='')`，variant `inline` 用在小卡片；JS：`createStatus(text, {compact, onRetry})`；超過 `LOADING_DELAY` 才顯示載入中 |
| `sticky-head` | 手機捲動時停在畫面上方的表頭 | class：`sticky-head` |
| `tag` | 小標籤 | `tag(text, variant='')`、`pitch(type, name, variant='')` 球種（variant `column` 是手機翻轉表的欄頭）、`value(field, values, compact=false)` 依欄位型別選擇標籤或文字；`compact=true` 時勝敗顯示成中文 |
| `timeline` | 時間軸；手機先顯示三筆 | `timeline([{date, type, description}])` |
| `tooltip` | 桌機的表頭說明、公式、對照表 | 元素加 `attrs(field, legend=none)`，外層加 `data-component="tooltip"`；示意圖用 `data-diagram` |

## 3. `components/stats/`：顯示數據

| 零件 | 用途 | 呼叫方式 |
|---|---|---|
| `charts` | 圖表外框與繪製 | `charts(items)`；收到 `charts-update` 時畫圖，見第 6 節 |
| `pitch-log` | 逐球紀錄。桌機在比賽表格內展開；手機是底部面板，含該場數據、依打席分組的清單、進壘位置 | 桌機：比賽清單加 `data-component="collapse pitch-log"`，每場放 `<div class="pitch-log" data-src="網址">`。手機：`stat-rows` 傳 `panel='pitch-log'` |
| `pitch-mix` | 各球數配球比例：桌機是表格，手機是色條 | 桌機 `render(usage, field, legend=none)`、手機 `render(usage, label='type')` |
| `pitch-video` | 逐球影片：桌機是視窗，手機直接進全螢幕 | JS：`videoAttributes(pitch)` 是播放按鈕的 `data-*` 屬性，沒有影片時是空字串；`findVideo(button.dataset)` 回傳網址，沒有影片時是 `null`。桌機 `openVideo(button.dataset)`；手機 `videoButton(pitch)`、`prepareVideo(container)`、`playVideo(點擊的元素)`、`stopVideos(container)`（收合或關閉時呼叫）；載入中只有按鈕顯示「影片載入中」，載入完直接進全螢幕 |
| `stat-matrix` | 手機翻轉表：一列一項數據，一欄一個年度或球種。點一列看走勢與說明（一次只展開一列），點「N隊」展開該年各隊 | `render(spec, columns)`，`spec.mobile` 為 `Matrix`；`spec.by_year` 的資料先經過 `views/rows.py::year_columns` |
| `stat-rows` | 手機逐筆清單：筆數很多時用（比賽、守備），一列一筆 | `render(spec, rows, panel='')`，`spec.mobile` 為 `Rows`；`panel` 是點一列要啟動的零件，空字串時原地展開 |
| `stat-strip` | 一排「數值＋標籤」 | `strip(fields, values, variant='', note=none, hint='')`，variant `boxed`、`card` |
| `stat-table` | 桌機數據表，含展開明細 | `render(spec, rows, legend=none)`；自己組表格時以 `{% call x.frame(components='', variant='') %}` 包住（捲動容器與 `<table>`），內容用 `th(field)`、`head(spec)`、`cells(spec, row, arrow=false)` |

## 4. `components/player/`：介紹球員

| 零件 | 用途 | 呼叫方式 |
|---|---|---|
| `next-game` | 下一場比賽 | `next_game(game)` |
| `player-card` | 列表頁卡片、排序與姓名篩選 | `player_card(card, strips, url, order)`、`grid(cards, strips, page_url, empty)`、`sort_buttons()`；外層加 `data-component="player-card"`，裡面必須有 `player-search` 的搜尋框與 `[data-search-empty]` 元素 |
| `player-hero` | 球員頁摘要 | `player_hero(hero, strips)` |
| `player-search` | 姓名搜尋框；手機點放大鏡才展開 | `{% call search_bar(variant='') %}左側內容{% endcall %}`，輸入時送出 `player-search`（detail `{query}`） |
| `role-switch` | 投打切換；標示 `data-role` 的內容只在該角色顯示 | `role_switch([{role, label, hand}])` |

## 5. `components/shell/`：頁面的框架

| 零件 | 用途 | 呼叫方式 |
|---|---|---|
| `block` | 載入內容、換年份、換裝置、載入狀態 | 由 `render/parts.py` 輸出，不直接呼叫 |
| `menu` | 網站選單：桌機是頁首的連結，手機由頁首往下展開（同一份 HTML，開關用瀏覽器的 popover，JS 只在換成桌機版面時關閉它）。手機面板最下方是更新時間與作者連結 | `menu(groups, active, page_url, updated)`，由 `site-header` 使用 |
| `page-message` | 整頁只有一段訊息，例如 404 | `page_message(title, text, url, action)` |
| `section` | 區塊的外框與標題 | class：`section`、`section__title`、`section__body`、`section__stack`＋`section__part`（面板內多個小節）。變體寫在 `Block.frame`，只管外觀：`card`、`tinted`、`chart`、`title-on-mobile`（標題只在手機顯示）。手機上 `card` 是有標題列的卡片，其他區塊不加外框 |
| `site-header`、`site-footer` | 頁首與頁尾 | `site_header(groups, active, page_url, updated)`、`site_footer()`，只由 `base.j2` 使用 |
| `tabs` | 分頁導覽：桌機在上，手機在底部、往下捲時收起 | `visibility(tab_keys)` 放在 head，`nav(tabs)`；面板為 `<div data-panel="key">`，圖示是 `tabs/icons/<key>.svg` |

## 6. 圖表

每張圖一支 `components/stats/charts/<名稱>.js`，有自己的樣式時加 `<名稱>.css`：

- `render(el, data, {compact, field})`：畫進 `el`；需要清理時回傳清理函式。`compact` 為手機尺寸，`field` 是「數據」選單選到的欄位定義。
- `loadLibrary()`（選用）：需要外部套件時匯出，`charts.js` 會在閒置時先載入。

圖表專用的工具在 `charts/kit/`，新圖表不要重寫；數字格式與球種名稱、顏色不限圖表使用，在 `core/`（第 7 節）：

| 檔案 | 函式 |
|---|---|
| `tooltip.js` | `attachTooltip(root, selector, content)`：跟著游標的提示框 |
| `legend.js` | `legend(items, {upper})`：圖例 HTML |
| `axis.js` | `ticks(min, max, step)`、`gridLine(...)`、`label(x, y, text, kind)`：SVG 座標軸，`label` 會轉義文字 |

## 7. `core/` 函式

只放兩個以上零件會用到的工具；只有一個零件用的，放在那個零件裡。`core/baseball/` 例外：依意義放，球種、投球結果與逐球欄位不論有幾個零件使用都在這裡。

| 檔案 | 函式 | 用途 |
|---|---|---|
| `state.js` | `state.tab`／`.role`／`.layout`、`setTab(tab)`、`setRole(role)`、`onChange(listener)`、`isActive(el)`、`inRole(el)` | 分頁、角色、裝置的唯一來源；只有它讀寫網址與判斷螢幕寬度 |
| `boot.js` | 無匯出 | 內嵌在 head，繪製前設定初始狀態 |
| `mount.js` | `mountAll(container)`、`preload(container)`、`reloadPage()` | 啟動 `data-component` 的零件；動態插入內容後要呼叫 `mountAll`，回傳是否全部成功。模組下載失敗時，重試只能用 `reloadPage`（瀏覽器會記住失敗的模組） |
| `idle.js` | `whenIdle()` | 等頁面載入完成且瀏覽器閒置。預載前先 `await` 它，不另做佇列：檔案小，而且同一網址只抓一次。目前用於 `block`（最新一年）與 `tooltip`（KaTeX） |
| `net.js` | `fetchJson(url)`、`fetchOnce(url, parse)`、`loadScript(src, integrity)`、`loadStylesheet(href, integrity)` | 所有下載都用它：同一網址只下載一次，失敗可重試 |
| `dom.js` | `escapeHtml(value)`、`readJson(name, root)` | 轉義文字、讀取內嵌的 JSON |
| `format.js` | `formatValue(field, value)`、`formatPercent(value, decimals=1)` | 數值轉成顯示文字，缺值一律 `-` |
| `motion.js` | `slide(el, open)`、`moveWith(elements, change, duration)`、`glide()`、`reduceMotion()` | 展開收合的高度動畫（`el` 本身不可有上下內距），回傳該動畫，直接切換時沒有；改變版面並讓元素滑到新位置；共用的動畫曲線（`tokens.css` 的 `--glide`）；是否要減少動態效果 |
| `popover.mobile.js` | `closeOnDesktop(popover)`、`hasFullscreenVideo(container)` | 換成桌機版面時關閉手機的 popover，裡面的影片在全螢幕播放時不關；有沒有影片正在全螢幕播放 |
| `baseball/pitch-types.js` | `pitchName(code)`、`pitchColor(code)`、`pitchInfo(code)`、`pitchClass(code)` | 球種代碼查中英文名稱、顏色與 class，來源是 `constants.py` 的 `PITCH_TYPES` |
| `baseball/pitch-fields.js` | `PITCH_FIELDS`、`fieldLabel(key)`、`fieldText(key, pitch)`、`ballCount(pitch)` | 逐球紀錄的欄位定義，來源是 `fields/tables.py` 的 `PITCH_LOG`；`fieldLabel`、`fieldText` 已轉義；投球前的好壞球數 |
| `baseball/pitch-results.js` | `RESULT_ZH` | 每一球結果的中文 |

## 8. 零件怎麼運作

- 每個零件的主檔與資料夾同名（可以帶裝置後綴），用不到的不建立。加入資料夾後 build 會自動收集，不必登記。同一個零件的 CSS，主檔排最前面，其他檔案才蓋得過它。
- 有行為的零件在元素上加 `data-component`，主檔的 JS 匯出 `mount(root)`；想在閒置時先準備東西，另外匯出 `preload(root)`。同一個元素的同一支模組只啟動一次；`<零件>.desktop.js`、`<零件>.mobile.js` 只在該裝置啟動，換裝置後補上另一種。
- 不可用寫死的 id 找元素（`menu` 的 `site-menu` 是例外：每頁只有一個，瀏覽器的 `popovertarget` 必須用 id）。`data-controls` 會自動產生 `aria-controls` 需要的 id。
- 零件之間以會冒泡的事件溝通：`collapse-open`、`filter-change`、`player-search`；`block` 對圖表送 `charts-update`（detail `{data, level, field, compact}`）。
- 資料放進 `innerHTML` 前一律經過 `escapeHtml`；內嵌 JSON 一律用 `tojson_safe`。
- 畫面一出現就能操作的零件，要列入該頁樣板的 `preload_components`，否則剛載入時點了沒反應。只列零件本身；它 `import` 的檔案由 build 找出來一起預載。

## 9. 手機的版面

- 內容短的區塊（`Block.frame` 為 `card`）、球員摘要與列表頁的控制列放在有外框的卡片裡。數據表格、逐筆清單與圖表需要寬度，不加外框；區塊之間以橫跨螢幕的分隔帶隔開（`styles/layout/player.css`），區塊內的小節以細線隔開（`section.css`）。
- 文字與數字對齊 `--gutter`、`--value-start`、右側 `--gutter` 三條線，分隔線由 `--gutter` 畫到螢幕右緣。
- 不靠左右滑動才看得到內容。欄位放不下時，改成往下排、展開或放進底部面板；只有 `stat-matrix` 第四欄以後的年度或球種可以左右滑，並標出還有幾欄。
- 數據表的亮度表示「這是什麼」，不表示哪項數據比較重要：數字亮白，項目名稱、較舊年度、`%` 依序變暗，缺值最暗。展開中的列用底色（`--row-open`）表示，不靠亮度。
- 動畫只回應使用者的操作，並尊重 `prefers-reduced-motion`。
