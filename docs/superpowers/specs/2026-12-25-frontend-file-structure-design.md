# 前端檔案架構整理

日期：2026-12-25
狀態：已實作。設計上的改變已更新在各節；個別 CSS 宣告屬於哪種裝置，以程式為準
範圍：`src/` 全部；`site_builder/render/` 只改收集、渲染 `src/` 與輸出頁面的部分

## 1. 為什麼做

擁有者要的是：看到檔名就知道它做什麼；改一個東西只需要去一個地方；之後加新頁面、讓 agent 接手時，架構不會走樣。

現況的四個問題：

1. **同一個零件分散兩處。** 17 個零件的桌機樣式在 `components/`、手機樣式在 `mobile/components/`。
2. **手機先套桌機樣式，再一條條還原。** 例如 `section` 的外框、`timeline` 的時間線、`tabs` 的按鈕，手機檔有大量 `none`、`0`、`auto`。
3. **`basic` 與 `composite` 的界線靠判斷。** `tabs`、`timeline` 放哪邊都說得通，新零件沒有明確的位置。
4. **加新頁面要改共用檔。** 所有頁面的排版在同一支 `pages.css`，所有頁面的產生程式都在 `site.py`，`parts.py` 直接讀球員頁的分頁清單。

## 2. 目標、不做、失敗條件

**目標**

- `pages/` 只組裝，零件只管自己，`styles/` 只管全站與排版。
- 一個零件的所有檔案在同一個資料夾，兩種裝置的外觀在同一支 CSS。
- 每個樣式值只寫一次，不先寫再還原。
- 新頁面只新增檔案，除了登記的那一行，不必改別頁的檔案。
- 能用程式檢查的規則由 build 檢查，錯誤訊息直接說該放哪裡。

**不做**

- 不改畫面、文字、數據、網址。唯一的例外是第 11 節的 bug。
- 不改數據計算、資料庫、欄位定義。
- 不把 `views/blocks.py`、`fields/tables.py` 拆成一個區塊一支。討論過，但不在這次範圍；新增表格區塊仍要改 `tables.py`、`views/blocks.py`、`tabs.py` 的 `PLAYER_TABS`。
- 不預先寫比賽報告、數據文件、其他國家需要的程式（第 13 節只記錄屆時要做什麼）。
- 不引入打包工具、前處理器、框架。不搬 `src/data/roster.json`。

**怎樣算失敗**

- 任何一頁在任何一種裝置的畫面和整理前不同。
- 規則需要「這個檔案比較特別」的例外。
- 整理完後，加一個零件或頁面要動的地方比現在多。

## 3. 考慮過的做法

| 做法 | 取捨 | 結果 |
|---|---|---|
| 裝置分成獨立資料夾（現在的 `src/mobile/`） | 一眼看到所有手機檔，但改一個零件要開兩處 | 不採用 |
| 每個零件三支 CSS：共用、`.desktop`、`.mobile` | 裝置只有一種寫法，但改一個標籤的間距要對照三支 | 不採用 |
| 依頁面放：功能的檔案放進 `pages/<頁>/` | 找功能最直接，但 `pages/` 混入樣式，第二頁要用時得搬家 | 不採用 |
| 另設 `features/` 放只用一次的功能 | 看得出影響範圍，但同樣有搬家問題，與 `components/` 界線模糊 | 不採用 |
| **`pages/` 只有樣板，零件全在 `components/` 並依用途分四組，排版在 `styles/layout/`** | 換零件與改外觀在不同資料夾 | **擁有者選定** |

## 4. 架構

```
src/
├── CLAUDE.md                 給 agent 的規則（第 10 節）
├── pages/                    只有 j2：這一頁放哪些零件
│   ├── base/base.j2          <head>、骨架
│   ├── list/list.j2          現役與退役共用
│   ├── not-found/not-found.j2
│   └── player/
│       ├── player.j2
│       └── blocks/           <key>.j2，或 <key>.desktop.j2＋<key>.mobile.j2
├── components/               一個零件一個資料夾，只管自己
│   ├── ui/                   avatar button collapse facts filter-bar overlay-scroll
│   │                         sheet status sticky-head tag timeline tooltip（12）
│   ├── stats/                charts pitch-log pitch-mix pitch-video stat-matrix
│   │                         stat-rows stat-strip stat-table（8）
│   ├── player/               next-game player-card player-hero player-search role-switch（5）
│   └── shell/                block menu page-message section site-footer site-header tabs（7）
├── core/                     沒有外觀的共用 JS
│   └── baseball/             pitch-types.js、pitch-results.js、pitch-fields.js
├── styles/
│   ├── tokens.css            所有變數
│   ├── defaults.css          標籤的預設樣式
│   ├── layout/               一頁一支：base、list、player、not-found
│   └── states.css            必須壓過零件的隱藏狀態
├── assets/                   logo.svg、favicon.png
└── data/roster.json
```

整理後 147 個檔案（原本 141 個）。多出來的主要是圖表 CSS 拆成一張圖一支、頁首與頁尾成為零件。

### 4.1 每一層負責什麼

| 位置 | 負責 | 可以放 | 不可以 |
|---|---|---|---|
| `pages/` | 這一頁有哪些零件、傳什麼資料 | `.j2` | CSS、JS、排序與計算 |
| `components/` | 零件自己的 HTML、外觀、互動 | `.j2`、`.css`、`.js`、圖示 | 知道自己在哪一頁、決定自己擺在哪裡 |
| `styles/layout/` | 零件在頁面上的欄數、順序、間距，以及區塊之間的分隔帶 | `.css` | 改零件的外觀 |
| `core/` | 網站怎麼運作 | `.js` | 產生畫面 |
| `core/baseball/` | 球種、投球結果、逐球欄位 | `.js` | |

### 4.2 新零件放哪一組

依序問，第一個符合的就是答案：

1. 顯示數據（表格、數值、圖表、逐球、影片）→ `stats/`
2. 介紹球員或球員近況 → `player/`
3. 頁面的框架、導覽、區塊外框 → `shell/`
4. 都不是 → `ui/`

- 只分一層，組內不再分組。零件名稱全站不可重複。
- 組別只影響路徑，class 與 `data-component` 不含組名，之後換組不必改名。
- 出現新的對象（例如比賽）時才新增一組，並登記在 `render/assets.py` 的 `COMPONENT_GROUPS`。

### 4.3 引用方向

```
pages → shell、player → stats → ui → core/baseball → core
```

- 只能往右引用，可以跳過中間。`shell` 與 `player` 不互相引用。
- 同一組內可以互相引用，不可循環。
- 頁面之間不可互相引用，`pages/base/` 例外。
- 桌機檔不可引用手機檔，反之亦然；沒有後綴的檔案不可引用有後綴的。

以現有的 117 個 `import`／`include` 套上新位置檢查過，沒有方向衝突、沒有循環，也沒有跨裝置的引用。唯一的反向依賴是 `stat-rows` 用字串寫死 `pitch-sheet`，見 6.2。

### 4.4 零件之間的樣式

- 零件**內部**的排列由零件自己決定，包含裡面的其他零件。例如頭像在卡片裡的位置寫在 `player-card.css`。
- 外層零件只能決定內層的位置與大小。要不同外觀時，在內層零件加變體。
- `collapse--open` 這類狀態 class 是公開介面，其他零件可以依它改變**自己**的外觀。
- 零件的根元素不設外距。唯一例外是用負的 `--bleed` 延伸到外框邊緣：`--bleed` 由 `section` 提供，卡片是它的內距，手機沒有外框的區塊是 `--gutter`；零件不在 `section` 裡時當作 0。

## 5. 裝置的寫法

### 5.1 兩種寫法，依「整支」或「部分」決定

| 情況 | 寫法 | 例子 |
|---|---|---|
| 整支檔案只給一種裝置用 | 檔名加 `.desktop` 或 `.mobile` | `stat-table.desktop.css`、`tabs.mobile.js` |
| 同一支 CSS 裡有些值不同 | `@media (--desktop)`、`@media (--mobile)` | `stat-strip.css` |

- 樣板與 JS 只用後綴，不在內容裡判斷裝置。例外：`charts` 的畫布尺寸仍由 `compact` 參數決定，因為兩種裝置是同一張圖。
- 有後綴的 CSS 由 build 整支包上 media query，裡面不可再寫 `(--desktop)`、`(--mobile)`。

### 5.2 build 代入寬度

| 寫法 | build 換成 |
|---|---|
| `(--mobile)` | `(max-width: 768px)` |
| `(--desktop)` | `(min-width: 768.02px)` |

- 可以和其他條件合用：`@media (--mobile) and (prefers-reduced-motion: reduce)`。
- 用 768.02 而不是 769：縮放後的寬度可能有小數，769 會留下兩邊都不符合的空隙。也不能用 768.01：Chromium 比較寬度時有約 1/64 px 的容差，實測寬度剛好 768 時兩個條件會同時成立。
- 不用 `not all and (max-width: 768px)`：它不能再接其他條件。
- 兩個字串定義在 `site_builder/constants.py`（`MOBILE_QUERY`、`DESKTOP_QUERY`）。JS 從 `<html data-mobile-query>` 讀，由 `base.j2` 輸出。現在 `assets.py`、`boot.js`、`state.js`、`pages.css` 各寫一份。

### 5.3 每個值只寫一次

- 兩種裝置**相同**的宣告寫在 media query 外面。
- **不同**的宣告兩邊各寫在自己的區塊，不可一邊寫在外面、另一邊再蓋掉。
- 只在一種裝置出現的元素、變體，寫進該裝置的區塊。

**裝置區塊緊跟在它所屬的規則後面，不集中在檔尾。** 這是正確性的要求：變體和主體的權重相同，靠先後順序決定勝負。以 `button` 為例，若桌機的 `.button { font-size }` 放到檔尾，就會蓋掉前面的 `.button--large`。

```css
.stat-strip__label { text-transform: uppercase; color: var(--text-2); }

@media (--desktop) {
    .stat-strip__label { margin-top: 0.1rem; font-size: 0.65rem; }
}

@media (--mobile) {
    .stat-strip__label { margin-top: 2px; font-size: var(--text-note); }
}

.stat-strip--card .stat-strip__label { color: var(--text-3); }
```

### 5.4 刪除手機的還原樣式之前要確認

手機檔裡的 `0`、`none`、`normal` 有三種來源，只有第一種可以刪：

| 還原的對象 | 處理 | 例子 |
|---|---|---|
| 我們自己的桌機樣式 | 桌機的值移進 `(--desktop)` 後刪除 | `.section` 的 `box-shadow: none` |
| 瀏覽器預設 | **保留** | `button`、`select` 的 `border`、`background`、`padding`；`dl`、`dd`、`p`、`h1`–`h4` 的 `margin`；`[popover]` 的定位與外框 |
| `defaults.css` | **保留** | `h1`–`h4` 的 `letter-spacing: 0`（預設是 -0.025em） |

### 5.5 CSS 的優先順序

layer 由低到高：

```
tokens → defaults → ui → stats → player → shell → layout → states
```

- 取代現在的 `tokens, base, basic, composite, pages, mobile, states`。
- 組別的順序就是引用方向的反向，所以**外層零件一定蓋得過內層零件**，不靠權重。同組內互相調整的只有 `pitch-mix`→`stat-table`、`pitch-log`→`stat-rows`，現有選擇器的權重都比對方高。
- 同一個零件內，與資料夾同名的檔案（含 `.desktop`、`.mobile`）排最前，其餘依路徑排序。
- `constants.py` 產生的球種顏色接在 `ui` 的最後，與現在接在 `basic` 最後相同。
- 不再需要 `mobile` layer：桌機的值不會進到手機，沒有東西要蓋。

### 5.6 合併時會改變畫面的陷阱

`mobile` layer 現在蓋過所有共用規則，不論權重。移除之後，**留在外面的共用規則只要權重較高，就會反過來蓋掉手機的值**。逐條比對後，以下幾處不能只搬動：

| 位置 | 會發生什麼 | 處理 |
|---|---|---|
| `button.css` 的 `.button:hover` | 權重高於手機的 `.button--wide`，「顯示更多」點擊後底色會變 | 共用改為 `.button:hover:where(:not(.button--wide))`。一定要用 `:where()`：直接寫 `:not()` 會提高權重，滑過時反過來蓋掉「已選取」與 `--primary` 的顏色 |
| `role-switch.css` 的 `prefers-reduced-motion` 規則 | 現在只對桌機有效，手機由全站規則處理 | 改為 `@media (--desktop) and (prefers-reduced-motion: reduce)` |
| `player-search.css` 的 `prefers-reduced-motion` 規則 | 手機也需要：全站規則只把時間縮短成 0.01ms，輸入框的 `visibility` 仍有一段轉場，點放大鏡時還是隱藏的，`focus()` 會失敗 | 兩種裝置都保留 |
| `menu.css` 的 `.menu__item:hover` 底色 | 手機目前還原成透明 | 底色移進 `(--desktop)`，文字顏色留在共用 |
| `tabs`、`player-card`、`timeline` 的 `:hover` | 手機目前全部還原 | 整條移進 `(--desktop)` |
| 其他 `:hover`（`button`、`filter-bar`、`role-switch`） | 手機沒有還原，點擊後會短暫套用 | 沒被還原的宣告**留在共用**，移走就會改變畫面 |
| `mobile/tokens.css` 的減少動態效果規則 | 用了 `!important`；`!important` 在 layer 之間的優先順序是反過來的 | 移到 `defaults.css` 後仍然最優先，結果相同。條件寫成 `(--mobile) and (prefers-reduced-motion: reduce)`，桌機才不會多出這條規則 |

## 6. 每個零件怎麼拆

讀法：

- **共用**：留在 media query 外面的宣告。**桌機**、**手機**：各自放進 `(--desktop)`、`(--mobile)`。
- 「原樣」代表搬過去，內容不改。沒列出的宣告都屬於原樣。
- 手機檔原有的數值全部保留，只列要刪掉的還原與重複。
- 選擇器為了提高權重而多寫的部分（例如 `.stat-strip .stat-strip__label`）一律簡化成單一 class。
- `src/mobile/` 有幾支檔案正在修改、尚未 commit（步驟 0）。以屆時的內容為準，拆法不變。

### 6.1 `components/ui/`

#### `avatar`：頭像，載入失敗時換備用圖，再換成文字

檔案：`avatar.j2`、`avatar.js` 原樣；`avatar.css` 合併。

| | 內容 |
|---|---|
| 共用 | `.avatar` 的 `display`、`align-items`、`justify-content`、`flex-shrink`、`overflow`、`font-weight`、`background`、`border-radius`；`.avatar img` 整條 |
| 桌機 | `.avatar` 的 `width`、`height`、`font-size`、`border`；`.avatar--large` 整條 |
| 手機 | `.avatar`、`.avatar--large` 的寬、高、字級 |
| 刪除 | 手機的 `border: 0` |

`.avatar--large` 在手機是 64px，`player-hero` 又寫了一次 `--portrait: 64px`。改為 `tokens.css` 的手機變數 `--portrait`，兩邊都讀它。

#### `button`：按鈕

檔案：`button.css` 合併。

| | 內容 |
|---|---|
| 共用 | `.button` 的 `display`、`font-weight`、`color`、`background`、`border`、`border-radius`、`cursor`、`transition`；`:hover`（寫法見 5.6）；`[aria-pressed]`、`--primary`；`--large` 整條 |
| 桌機 | `.button` 的 `padding`、`font-size`（緊跟在 `.button` 後） |
| 手機 | `.button:not(.button--wide, .button--large)` 與它的 `::after`；`--wide`、`--wide:active`，並補上原本寫在共用檔的 `display`、`width`、`padding: 0.5rem 1rem` |
| 刪除 | 桌機的 `--wide`、`--wide:active`；手機 `--wide:active` 的 `opacity: 1` |

`--wide` 只有手機的時間軸在用（「顯示更多」，桌機隱藏），所以整個變體都屬於手機。手機的 `:not(…)` 要保留：觸控範圍的 `::after` 不可加到 `--wide` 與 `--large`。

#### `collapse`：展開收合

檔案：`collapse.js` 原樣；`collapse.css` 改寫。

| | 內容 |
|---|---|
| 共用 | `[data-collapse-trigger]` |
| 桌機 | `.collapse__arrow`、`--inline`、展開時的旋轉、滑過時的顏色。箭頭只有 `stat-table` 會輸出 |

#### `facts`：名稱與內容的對照清單

檔案：`facts.j2` 原樣；`facts.css` 合併。

| | 內容 |
|---|---|
| 共用 | `.facts dt` 的 `color` |
| 桌機 | `.facts` 的 `margin`；`dt` 的 `margin-top`、`font-size`；`dd` 整條 |
| 手機 | 全部原樣。`margin: 0` 是還原 `dl`、`dd` 的瀏覽器預設，要保留 |

#### `filter-bar`：下拉選單列

檔案：`filter-bar.j2`、`filter-bar.js` 原樣；`filter-bar.css` 合併。

| | 內容 |
|---|---|
| 共用 | `.filter-bar` 的 `align-items`（手機的 grid 也在用）；`__label` 的 `white-space`、`color`；`__select` 的 `appearance`、`font-family`、`color`、`cursor`、箭頭圖片（`tokens.css` 的 `--select-arrow`）與 `no-repeat`；`:hover`、`:focus` 的 `outline` |
| 桌機 | `.filter-bar` 的 `display`、`flex-wrap`、`gap`；`__field`；`__label` 的 `font-size`、`font-weight`；`__select` 的 `padding`、`font-size`、`font-weight`、`background-color`、`background-position`、`border`、`border-radius`、`transition`；`:hover`、`:focus` 的 `border-color` |
| 手機 | 全部原樣。`__select` 的 `border: 0`、`border-radius: 0` 是還原 `select` 的瀏覽器預設，要保留 |

`background` 簡寫要拆成 `background-image`、`background-repeat`（共用）與 `background-color`、`background-position`（分裝置），箭頭圖片才不會寫兩次。圖片裡的灰色也是色碼，所以整個 `url(…)` 成為 `tokens.css` 的變數，不必替「色碼只寫在 tokens」開例外。

#### `overlay-scroll`（新）：滑鼠移入才出現的捲軸

檔案：`overlay-scroll.desktop.css`，由 `styles/base.css` 的 `.overlay-scroll*` 原樣搬來。`stat-table` 與 `pitch-log` 共用。

#### `sheet`：底部面板的外觀與拖曳關閉

檔案：`sheet.mobile.css`、`sheet.mobile.js`，原樣改名。內容不綁定逐球紀錄，之後任何手機面板都能用。

#### `sticky-head`（新）：手機捲動時停在畫面上方的表頭

檔案：`sticky-head.mobile.css`。`stat-matrix` 與 `stat-rows` 的表頭有五個相同的宣告與同一段說明，合成一個零件。

#### `status`：載入中、失敗、沒有資料

檔案：`status.j2`、`status.js` 原樣；`status.css` 合併。

| | 內容 |
|---|---|
| 共用 | `.status` 的 `display`、`flex-direction`、`justify-content`、`gap`、`margin`、`color`；`--inline` 的 `display`、`line-height` |
| 桌機 | `.status` 的 `align-items`、`min-height`、`padding`、`font-size`、`font-weight`、`text-align`；`--inline` 其餘宣告；`--compact` 整條 |
| 手機 | `.status` 的 `align-items`、`font-size` |
| 刪除 | 手機的 `min-height`、`padding`、`text-align`、`font-weight`、`color` |

手機的 `.status` 現在會蓋掉 `--inline` 與 `--compact` 的字級，所以這兩個變體的字級都只屬於桌機。

#### `tag`：小標籤

檔案：`tag.j2` 加變體；`tag.css` 合併並收回別的零件對它的修改。

| | 內容 |
|---|---|
| 共用 | `.tag`、`--pitch`、名冊狀態五種（`--active`、`--inactive`、`--injured`、`--restricted`、`--other`） |
| 桌機 | `--position`、`--home`、`--away`、`--event`（只有桌機表格輸出）；`--small` 的 `font-size` |
| 手機 | `--win`、`--loss`、`--save`、`--hold`（只有手機比賽清單輸出）；`--small`；新變體 `--column` |

兩處違反 4.4 的外部修改收回來：

| 現在 | 之後 |
|---|---|
| `player-card.css` 的 `.player-card__info .tag` | 併入手機的 `--small`：`font-size: var(--text-note)`、`font-weight: 600`、`line-height: 1.45`、`white-space: nowrap`，取代原本的 `font-size: inherit` |
| `stat-matrix.css` 的 `.stat-matrix__heads .tag` | 整條成為 `.tag--column`，放在 `.tag--pitch` 之後。`cqi` 仍以 `.stat-matrix` 為準，因為它是最近的容器 |

`pitch(type, name)` 增加參數 `variant=''`，`stat-matrix` 傳入 `'column'`。

#### `timeline`：時間軸

檔案：`timeline.j2` 原樣；`timeline.js` 改名 `timeline.mobile.js`（只有「顯示更多」）；`timeline.css` 合併。

| | 內容 |
|---|---|
| 共用 | `__date` 的 `font-variant-numeric`；`__type` 的 `font-weight`；`__item p` 的 `line-height` |
| 桌機 | 其餘全部，包含 `> button { display: none }`、`::before` 圓點、`:hover`、`:first-child`、`:last-child` |
| 手機 | `__list` 的外距；`__item` 的 `display`、`grid-template-columns`、`padding`；`__item + __item` 的分隔線；第四筆起隱藏；`__meta`；`__date`、`__type`、`p` 的位置與字級；`> button` 的 `margin-top` |
| 刪除 | 手機的 `display: block`、`overflow: visible`、`background: none`、`border: 0`、`border-radius: 0`、`box-shadow: none`、`::before { content: none }`、`letter-spacing: 0`、`opacity: 1` |

`p` 的外距兩邊都要寫完整（桌機 `0`、手機 `2px 0 0`），否則會出現 `p` 的瀏覽器預設。

#### `tooltip`：桌機的表頭說明

檔案：`tooltip.desktop.j2`、`tooltip.desktop.css`、`tooltip.desktop.js`、`zone-diagram.desktop.js`，原樣改名。手機的說明由 `stat-matrix` 展開，不用這個零件。

### 6.2 `components/stats/`

#### `charts`：圖表外框與四張圖

`charts.js`、`charts.j2`、`kit/*.js` 與四張圖的 JS 只改引用路徑。369 行的 `charts.css` 依「哪支 JS 輸出這個 class」拆開：

| 檔案 | class |
|---|---|
| `charts.css` | `.charts`、`__item`、`__item--half`、`__title`、`__stage`、`__svg`，以及手機的圖表分隔線 |
| `kit/axis.css` | `__grid` 與它的變體、`__text` 與它的變體（都是 `axis.js` 的 `kind` 參數） |
| `kit/legend.css` | `__legend`、`--upper`、`__legend-item`、`__swatch` 與它的變體 |
| `kit/tooltip.css` | `__tooltip`、`__tooltip-title`、`__tooltip-row` |
| `usage.css` | `__bar` |
| `movement.css` | `__point` |
| `trend.css` | `[data-chart="trend"]` 的圖例、`__trend` |
| `plinko.css` | `[data-chart="plinko"]`、`__splits`、`__split`、`__edge*`、`__node*`、`__ring*`、`__count*`、`__share`、`__tooltip-head*`、`__outcome*`、`__tooltip-pitch` |

有裝置差異的宣告：

| 檔案 | 桌機 | 手機 | 刪除 |
|---|---|---|---|
| `charts.css` | `.charts` 的 `grid-template-columns`、`gap`；`__title` 的 `margin`、`font-size`、`font-weight`、`text-align` | 同名宣告；`__item:not([hidden]) ~ __item` | — |
| `kit/legend.css` | `__legend` 的 `justify-content`、`gap`、`margin-top`、`font-size`、`font-weight`；`--upper` 的 `gap`、`margin-top`、`font-size`；`--upper` 內 `__legend-item` 的 `gap` 留在共用 | `__legend` 的同名宣告 | — |
| `trend.css` | 圖例的 `gap`、`margin`、`font-size` | 圖例的 `margin`；`__trend` 的 `position`、`margin-right`。圖高 260px 由 `trend.js` 設定，因為漸層也用同一個值 | — |
| `plinko.css` | `[data-chart="plinko"]` 的 `margin-top`；`__splits` 的 `grid-template-columns`、`gap`；`h4` 的 `margin`、`font-size`、`font-weight`、`text-align` | `__splits`、`h4` 的同名宣告 | 手機的 `[data-chart="plinko"] { margin: 0 }` |

新增一張圖：`charts/<名稱>.js`，有專屬外觀才加 `<名稱>.css`，再到 `render/tabs.py` 的 `CHARTS` 登記。

#### `pitch-log`：逐球紀錄

桌機是在比賽表格內展開，手機是底部面板。功能相同，所以是同一個零件。

| 檔案 | 內容 |
|---|---|
| `load.js` | 共用的載入流程（下方） |
| `pitch-log.desktop.js` | 展開比賽時載入並畫表格、按下時預先下載、播放影片 |
| `table.desktop.js` | 逐球資料 → 表格，原樣 |
| `pitch-log.desktop.css` | 原樣 |
| `pitch-log.mobile.js` | 建立面板、開啟一場、展開一球、關閉時暫停影片（`createSheet`、`togglePitch`、`onSheetClick`、`open`、`mount`） |
| `list.mobile.js` | 逐球資料 → 依打席分組的清單（`hasTracking`、`plateAppearances`、`detailHtml`、`pitchHtml`、`logHtml`） |
| `zone.mobile.js` | 進壘位置圖（`zoneSvg` 與它的常數） |
| `pitch-log.mobile.css` | 原 `pitch-sheet.css`，扣掉影片的部分 |

`load.js` 合併兩邊相同的「按下就先抓、超過 300ms 顯示載入中、失敗可重試」：

```js
/** 按下的瞬間先下載；失敗不處理，真正要顯示時會再抓一次。 */
export function prefetch(src)

/**
 * 抓一場的逐球資料，交給 draw(pitches) 畫進 el。下載或畫圖失敗時在 el 顯示重試按鈕。
 * isCurrent() 為 false 代表使用者已經改看別場，不再更新畫面。回傳是否畫成功。
 */
export async function showPitches(el, src, draw, { onRetry, isCurrent = () => true })
```

防止重複的方式兩邊不同，各自保留：桌機用 `data-loaded` 記住每場是否已載入，手機用 `isCurrent` 丟掉過期的結果。

其他調整：

- 欄位的名稱與數值文字（`pitch-sheet.js` 的 `label`、`value`）移到 `core/baseball/pitch-fields.js`，成為 `fieldLabel(key)`、`fieldText(key, pitch)`，因為 `list` 與 `zone` 都要用。
- 外框寬度 44 吋同時寫在 JS 與 CSS。改由 `zoneSvg` 算出比例 `44 / 13.5`，以 `--zone-scale` 帶入，CSS 只寫 `calc((var(--order) + var(--column-gap)) * var(--zone-scale))`。

#### `pitch-mix`：各球數配球比例

桌機是表格、手機是色條，沒有共用的樣式。桌機的表格由它自己用 `stat-table` 的 `frame` 畫出來，儲存格是它自己的內容，所以調整對齊與顏色不違反 4.4。

| 檔案 | 內容 |
|---|---|
| `pitch-mix.desktop.j2`、`.desktop.css` | 原樣。macro 由 `as_table` 改名 `render(usage, field, legend=none)` |
| `pitch-mix.mobile.j2`、`.mobile.css` | 原樣。macro 由 `as_bars` 改名 `render(usage, label='type')`，class 由 `pitch-mix-bars*` 改為 `pitch-mix*` |

#### `pitch-video`：逐球影片

| 檔案 | 內容 |
|---|---|
| `pitch-video.js` | 共用：`isTrusted`、`videoAttributes`、`findVideo` 與兩個網址常數 |
| `pitch-video.desktop.js` | 影片視窗：`close`、`createVideo`、`createMessage`、`open`、`openVideo` |
| `pitch-video.desktop.css` | 原 `pitch-video.css` |
| `pitch-video.mobile.js` | 原 `pitch-sheet/player.js`：`videoButton`、`prepareVideo`、`playVideo` |
| `pitch-video.mobile.css` | 由 `pitch-sheet.css` 移來的按鈕與播放器 |

它沒有 `mount`，由 `pitch-log` 引用。

#### `stat-matrix`：手機翻轉表

| 檔案 | 內容 |
|---|---|
| `stat-matrix.mobile.j2` | 原樣；球種標籤改傳 `'column'` 變體 |
| `stat-matrix.mobile.css` | 移除 `.stat-matrix__heads .tag`；根元素的外距改為 `calc(-1 * var(--bleed, 0px))` |
| `stat-matrix.mobile.js` | 左右滑、點一列、點年度的互動 |
| `plot.mobile.js` | 只負責畫圖的部分：`lineSvg`、`barSvg` 與 `PLOT_HEIGHT`、`PLOT_PADDING`、`BAR_WIDTH`、`BAR_HEIGHT` |

互動的三個部分不再拆：展開年度會改變欄寬，走勢圖與捲動位置都要跟著重算，它們共用同一組狀態。`${SUB}--open` 改寫成完整的 class 名稱，第 9 節的檢查才找得到。

#### `stat-rows`：手機逐筆清單

檔案：`stat-rows.mobile.j2`、`stat-rows.mobile.css`。

- **不再寫死要打開哪個零件**：`render(spec, rows, sheet=false)` 改為 `render(spec, rows, panel='')`。`panel` 是點一列要啟動的零件名稱，`gamelogs.mobile.j2` 傳入 `'pitch-log'`；空字串時原地展開。`data-component` 輸出 `panel or 'collapse'`。class `stat-rows--sheet` 不變。
- **欄寬計算移到 Python**：樣板裡的 `lengths|max * 9 + 13` 移到 `fields/tables.py` 的 `Rows.widths(rows)`，9（每個字的寬度）與 13（欄距）改成有說明的常數。
- 根元素的外距改用 `--bleed`，與 `stat-matrix` 相同。

#### `stat-strip`：一排「數值＋標籤」

檔案：`stat-strip.j2` 原樣；`stat-strip.css` 合併。

| | 內容 |
|---|---|
| 共用 | `__item` 的排列；`__value` 的 `font-weight`；`__label` 的 `text-transform`、`color`；`--boxed`、`--card` 內 `__item` 的 `align-items`；`--card` 的 `display`、`__item` 的 `flex-direction` 與 `justify-content`、`__label` 的 `color` |
| 桌機 | `.stat-strip` 的 `display`、`flex-wrap`、`gap`；`__value` 的 `font-size`、`font-variant-numeric`；`__label` 的 `margin-top`、`font-size`；`__note` 整條；`__hint`；`--boxed`、`--card` 其餘宣告 |
| 手機 | `.stat-strip` 的 grid 與 `align-items`；`__item` 的 `align-items`；`__value`、`__label` 的字級與行高；`__note`；`--boxed`、`--card` 的欄數與字級 |
| 刪除 | 手機的 `padding: 0`、`background: none`、`border: 0`、`border-radius: 0`、`letter-spacing: 0`、`font-variant-numeric: normal`、`__hint { display: inline }`，以及與共用重複的 `font-weight`、`color` |

簡化選擇器後要維持「主體在前、變體在後」，手機的 `--boxed`、`--card` 才蓋得過主體。

#### `stat-table`：桌機數據表

檔案：`stat-table.desktop.j2`、`stat-table.desktop.css`，原樣改名。

### 6.3 `components/player/`

#### `next-game`：下場比賽

檔案：`next-game.j2` 原樣；`next-game.css` 合併。

| | 內容 |
|---|---|
| 共用 | 根元素的 `display`、`flex-direction`；`__matchup` 的 `display`、`align-items`、`color`；`strong` 與 `__venue` 的 `color` |
| 桌機 | 根元素與 `__matchup` 的 `gap`；所有 `font-size`、`font-weight` |
| 手機 | 同名宣告；`__meta` 整條 |

`__venue` 在手機的 `font-weight: 400` 是預設值，可刪；`__time` 也是。

#### `player-card`：列表卡片、排序、姓名篩選

檔案：`player-card.j2`、`player-card.js` 原樣；`player-card.css` 合併。

| | 內容 |
|---|---|
| 共用 | `.player-card` 的 `display`、`overflow`；`__head` 的 `display`、`align-items`；`__subtitle` 的 `color`、`text-transform`；`__empty` 的 `display`、`align-items`、`justify-content`、`text-transform`、`color`；`__sort` 的 `display`、`align-items`；`__sort > span` 的 `font-weight`、`color` |
| 桌機 | `__grid` 的欄數；`__grid > .status` 的 `grid-column`；`.player-card` 其餘宣告與整條 `:hover`；`h2` 整條；`__subtitle` 其餘宣告；`__years::before`；`__empty`、`__sort` 其餘宣告 |
| 手機 | 原檔扣掉下列刪除項目 |
| 刪除 | `__grid` 的 `display: block`；`.player-card` 的 `border: 0`、`border-radius: 0`、`box-shadow: none`、`transform: none` 與 `:hover` 選擇器；`__years::before`；`__empty` 的 `min-height`、`padding`、`background`、`border`、`letter-spacing` |
| 移走 | `.player-card__info .tag` → `tag--small`；`__grid` 的負外距 → `styles/layout/list.css` |

`h2` 在手機是 `display: contents`，字級由裡面的 `__name` 與標籤自己設定，所以桌機的 `h2` 可以整條移走。

這個零件同時管卡片與整個清單，本來可以再拆出 `player-list`。這次不拆：兩者只在列表頁一起出現，而宣傳影片的擷取程式用到 `.player-card__grid`、`.player-card__sort`。

#### `player-hero`：球員頁摘要

檔案：`player-hero.j2` 原樣；`player-hero.css` 合併。

| | 內容 |
|---|---|
| 共用 | 根元素的 `align-items`、`background`、`border`；`__info` 的 `flex`；`__name-en` 的 `font-weight`、`color`；`__meta` 的 `display`、`flex-wrap`、`align-items`、`color` |
| 桌機 | 根元素的 `display`、`flex-wrap`、`gap`、`padding`、`border-radius`；`__info` 的 `min-width`；`h1` 整條；`__name-en` 的 `margin-left`、`font-size`；`__meta` 的 `gap`、`font-size`；`__position` 整條 |
| 手機 | 原檔。`--portrait` 改讀 `tokens.css` |
| 刪除 | 手機 `__name-en` 的 `margin: 0`、`__position` 整條 |

`align-items: center` 目前也作用在手機（頭像與姓名上下置中），所以留在共用；有投打切換時，手機的 `:has(.player-hero__switch)` 會改成靠上。手機 `h1` 的 `margin: 0` 與 `letter-spacing: 0` 要保留（5.4）。

#### `player-search`：姓名搜尋

| 檔案 | 內容 |
|---|---|
| `player-search.j2` | 原樣；圖示改為同資料夾的 `search.svg` |
| `player-search.js` | 兩種裝置都要的：輸入時送出 `player-search`、按 Enter 收鍵盤、上一頁還原文字後重新篩選 |
| `player-search.mobile.js` | 放大鏡、取消、Escape、展開動畫（`setOpen`、`close`），以及離開手機版面時收合（第 11 節） |
| `player-search.css` | 合併 |

`close` 清空輸入框後，改為送出 `input` 事件，由 `player-search.js` 負責篩選，兩支不必互相引用。

| | 內容 |
|---|---|
| 共用 | 根元素的 `display`、`gap`、`background`、`border`、`border-radius`、`box-shadow`；`--intro` 的 `justify-content`；`__lead` 的 `min-width`；`__lead p` 的 `color`；`svg`；`__field` 的 `position`、`display`、`align-items`、`gap`、`padding`、`color`、`border-bottom`；底線與它的展開；`input` 除字級以外的宣告 |
| 桌機 | `--gap` 的兩個值；根元素與 `--intro` 的 `align-items`、`padding`；`h2`、`p` 的字級、行高、外距；`__divider`；`__field` 的 `flex-shrink`、`width`；`input` 的 `font-size`；`__trigger`、`__cancel` 的 `display: none`；減少動態效果 |
| 手機 | 原檔 |
| 刪除 | 手機 `__field` 的 `width: auto` |

`__divider` 在手機要維持 `display: none`，因為 HTML 兩種裝置都有輸出。

#### `role-switch`：投打切換

檔案：`role-switch.j2`、`role-switch.js` 原樣；`role-switch.css` 合併。

| | 內容 |
|---|---|
| 共用 | 根元素的 `position`、`isolation`、`grid-auto-flow`、`grid-auto-columns`、`padding`、`background`；滑塊的位置、寬度、底色與切換時的位移；`button` 除下列以外的宣告；`:hover` 與選取的顏色；`:focus-visible`；`__hand` 的 `margin-left`、`font-weight`、`color` |
| 桌機 | 根元素的 `display`、`border`、`border-radius`；滑塊的 `border-radius`、`box-shadow`、`transition`；`button` 的 `padding`、`font-size`、`transition`；`__hand` 的 `font-size`；減少動態效果 |
| 手機 | 原檔 |
| 刪除 | 手機的 `border: 0`、`box-shadow: none` |

### 6.4 `components/shell/`

#### `block`：載入內容、換年份、換裝置

檔案：`block.j2`、`block.js`；`block.css` 刪除。

- `block.css` 唯一的規則（載入時保留高度）改寫在 `section.css` 的 `.section__body { min-height: var(--block-height, 0) }`，因為它設定的是 `section` 的元素。
- `block.js` 掛上內容時，在內容的根元素標上 `data-layout`（目前的裝置），原因見 7.2。

#### `menu`：網站選單

檔案：`menu.j2` 原樣；`menu.js` 改名 `menu.mobile.js`（只在換成桌機版面時關閉選單）；`menu.css` 合併。

| | 內容 |
|---|---|
| 共用 | `.menu` 的 `display`、`width`、`margin`、`padding`、`color`、`border`（還原 popover 的瀏覽器預設）；`__item` 的 `font-size`、`font-weight`、`line-height`、`color`；`:hover` 的 `color`；`:focus-visible`；`[aria-current]` |
| 桌機 | `.menu` 的 `position`、`inset`、`height`、`overflow`、`background`；`__panel`；`__toggle`、`__scrim`、`__desc`、`__updated` 的 `display: none`；`__item` 的 `padding`、`border-radius`；`:hover` 的底色 |
| 手機 | 原檔 |
| 刪除 | 手機的 `.menu` 的 `display: block`、`__panel` 的 `display: block`、`__item` 的 `border-radius: 0`、`:hover` 的 `background-color: transparent` |

#### `page-message`（新）：單一訊息頁

檔案：`page-message.j2`（`page_message(title, text, url, action)`，內容由 `404.j2` 搬來）、`page-message.css`（由 `layout.css` 搬來，兩種裝置相同）。根元素的外距移到 `styles/layout/not-found.css`。

#### `section`：區塊的外框與標題

檔案：`section.css` 合併。

| | 內容 |
|---|---|
| 共用 | `__body` 的 `min-height`；`__count` 的 `font-weight`；`__stack` 的 `display`；`__part`；`__subtitle` 的 `letter-spacing` |
| 桌機 | `.section` 整條；`__title`、`__filters`；`--title-on-mobile` 的隱藏；`__count` 其餘宣告與括號；`__stack` 的 `gap`；`__subtitle` 其餘宣告；`__group + __group`；`--chart`、`--card`、`--tinted` 的所有規則 |
| 手機 | `.section` 的 `min-width`；`__title`、`__count`、`__filters`、`__stack`、`__subtitle`；`--card` 與 `--tinted` 的外框；`--card` 的標題列與內距；`__group` |
| 刪除 | 手機 `.section` 其餘的還原；`__count` 的 `padding: 0`、`background: none`、`border: 0`、括號的 `content: none`；`display: block` 三處；`__filters` 的 `padding: 0` |

- 手機的 `.section__body` 提供 `--bleed: var(--gutter)`，`--card` 覆寫為 `16px`。`stat-matrix`、`stat-rows` 才能只用 `--bleed` 就延伸到外框或螢幕的邊緣。
- `--tinted .section__body` 的 `min-height: 0` 刪除，改由共用的預設值 0 提供，否則會蓋掉載入時保留的高度。
- 手機的 `__title` 簡化成單一 class 後，`--card > __title` 與 `__group __title` 的權重仍然較高，順序不變。

#### `site-footer`（新）、`site-header`（新）

| 檔案 | 來源 |
|---|---|
| `site-header.j2` | `base.j2` 的 `<header>`，macro `site_header(groups, active, page_url, updated)`，裡面引用 `menu` |
| `site-header.css` | `layout.css`、`mobile/shell.css` 的 `.site-header*`、`.brand*` |
| `site-footer.j2` | `base.j2` 的 `<footer>`，macro `site_footer()` |
| `site-footer.css` | `layout.css`、`mobile/shell.css` 的 `.site-footer*` |
| `threads.svg`、`github.svg` | `assets/icons/` |

| | `site-header` | `site-footer` |
|---|---|---|
| 桌機 | 根元素的 `padding`；`__left` 的 `gap`；`__brand` 的 `gap`；`__icon`、`__divider` 的 `height`；`__copy` 的 `padding-bottom`；`__name` 的 `font-size`、`letter-spacing`、`margin-right`；`__subtitle` 的 `font-size`、`color` | `gap`、`padding`、`font-size`；連結的 `gap`；圖示的 `fill` |
| 手機 | `height`；`__left` 的 `flex`、`justify-content`；`__time` 的隱藏；上列同名宣告與行高 | 同名宣告；連結的 `min-height`、`color` |
| 移走 | `margin-bottom` → `layout/base.css` | `margin-top` → `layout/base.css` |

`__left` 的 `gap: 2rem` 在手機目前仍然有效，兩端對齊時看不出來，但空間不足時會有影響，所以**留在共用**。

#### `tabs`：分頁導覽

| 檔案 | 內容 |
|---|---|
| `tabs.j2` | 原樣；圖示改為 `icons/<key>.svg` |
| `tabs.js` | 切換分頁、標記目前分頁、再點一次回到頂端 |
| `tabs.mobile.js` | 往下捲時收起（`SCROLL_SLOP`）、換分頁後加上 `tabs--tapped` 播放圖示動畫。用 `onChange` 的 `tab` 判斷，不要監聽點擊：`tabs.js` 先執行，那時已經分不出是不是點了目前的分頁 |
| `tabs.css` | 導覽列與按鈕，合併 |
| `icons.mobile.css` | `.tab-icon*` 的線條與填色、六個圖示的動畫、`@keyframes`。約 130 行，和導覽列無關，所以獨立一支 |
| `icons/*.svg` | 六個圖示，檔名去掉 `tab-` |

`tabs.css`：

| | 內容 |
|---|---|
| 共用 | `.tabs` 的 `display` 與三個 grid 宣告；`__button` 的 `font: inherit`、`cursor`、`touch-action`、`-webkit-tap-highlight-color` |
| 桌機 | `.tabs` 其餘宣告；`__button` 其餘宣告；`__button svg` 的隱藏；`:hover`；`[aria-current]` |
| 手機 | `.tabs`、`--hidden`、`__button`、`[aria-current]` 的 `color` |
| 刪除 | `.tabs` 的 `border: 0`、`border-radius: 0`；`__button` 的 `letter-spacing: 0`、`box-shadow: none`，以及為了蓋過桌機而列出的 `:hover`、`[aria-current]` 選擇器 |

手機 `__button` 的 `padding: 0`、`background: none`、`border: 0` 是還原 `button` 的瀏覽器預設，要保留。

### 6.5 class 改名

| 現在 | 之後 |
|---|---|
| `pitch-sheet` | `pitch-log__sheet` |
| `pitch-sheet__log`、`__log--basic` | `pitch-log__list`、`pitch-log__list--basic` |
| `pitch-sheet__video` | `pitch-video__button` |
| `pitch-sheet__player` | `pitch-video__inline`（桌機的 `__player` 是視窗外框，不同東西） |
| 其餘 `pitch-sheet__*` | `pitch-log__*`，與桌機的 `__play`、`__text`、`__last` 不重複 |
| `pitch-mix-bars`、`pitch-mix-bars__*` | `pitch-mix`、`pitch-mix__*` |
| `brand`、`brand__*` | `site-header__brand`、`site-header__*` |

宣傳影片（`promo/capture/`）用到的 class 都不在改名範圍，已逐一核對。

## 7. build 與執行

### 7.1 `render/assets.py`

- 依檔名判斷裝置：`.mobile.css`、`.desktop.css` 整支包上 5.2 的 media query；沒有後綴的 CSS 代入 `(--mobile)`、`(--desktop)`。
- 組別清單 `COMPONENT_GROUPS = ("ui", "stats", "player", "shell")` 只寫在這裡，CSS 的 layer 順序與第 9 節的引用方向都由它推導。
- JS 收集 `core/**/*.js` 與 `components/**/*.js`。
- `components()` 改為回傳 `{零件: {"all": 路徑, "desktop": 路徑, "mobile": 路徑}}`，沒有的不列。
- `preload_modules()` 一併回傳裝置，樣板輸出 `<link rel="modulepreload" media="…">`，只預載目前裝置的檔案。不支援 `media` 的瀏覽器會兩份都下載，功能不受影響。

### 7.2 `core/mount.js`

- 啟動與預載零件時，載入 `all` 與目前裝置的模組。已啟動的紀錄由「元素＋零件」改為「元素＋模組」。
- **裝置看元素最近的 `data-layout`，不是直接看螢幕。** `<html>` 上已經有這個屬性，`block.js` 掛上內容時也在內容標上它所屬的裝置。還沒掛進頁面的內容（預載時）用 `state.layout`。
  - 原因：不在目前分頁的區塊，換裝置後仍留著舊裝置的內容，點到那個分頁才換掉。只看螢幕的話，會把手機的 `pitch-log` 啟動在桌機表格上。
- 裝置改變時，`main.js` 對整頁再執行一次 `mountAll`，補上另一種裝置的模組。
- 模組啟動後不會卸載。裝置專用的 JS 若在頁面上留下另一種裝置看得到的狀態（例如開著的面板、`inert`），離開該裝置時要自己收掉。

### 7.3 `render/parts.py`

- 表格零件的樣板路徑統一為 `components/stats/<零件>/<零件>.<裝置>.j2`，兩種裝置走同一行程式。
- 要不要把列轉成「一年一欄」由 `Table.by_year` 判斷：`Matrix` 而且第一欄是年度。守備表的第一欄也是年度，但用 `Rows`，不可轉。現在用 `Block(table=…)` 登記非年度的 `Matrix`，會在 build 中途丟出 `KeyError: 'year'`。
- `views/rows.py::timeline()` 改名 `year_columns()`，不再和 `timeline` 零件混淆。
- 不再直接讀球員頁的分頁清單與篩選選項，見 12.2。

### 7.4 `core/`

| 檔案 | 改變 |
|---|---|
| `boot.js`、`state.js` | 分界改讀 `<html data-mobile-query>` |
| `main.js`、`mount.js` | 7.2 |
| `motion.js` | 常數 `GLIDE` 改為函式 `glide()`，用到時才讀 `tokens.css` 的 `--glide`，曲線只寫一次；增加 `moveWith`，合併列表排序與搜尋列兩份「從舊位置滑到新位置」 |
| `popover.js` | 改名 `popover.mobile.js`，只有手機的 `sheet` 與 `menu` 使用 |
| `pitch-*.js` | 移到 `baseball/`；`pitch-fields.js` 增加 `fieldLabel`、`fieldText`（6.2） |
| `dom.js`、`format.js`、`idle.js`、`net.js` | 不變 |

`core/baseball/` 與 `core/` 分開，是因為一邊回答「棒球的東西代表什麼」，另一邊回答「網站怎麼運作」。之後加打擊結果、守備位置時有明確的位置。

## 8. `styles/` 與 `pages/`

### 8.1 `styles/`

| 檔案 | 內容 | 來源 |
|---|---|---|
| `tokens.css` | 所有變數。手機的尺寸包在 `(--mobile)`；`--glide` 移到外面，兩種裝置都讀得到。新增 `--portrait`、`--select-arrow` | `tokens.css`、`mobile/tokens.css` 的變數 |
| `defaults.css` | 盒模型、內文、標題、連結、捲軸；手機的 `-webkit-tap-highlight-color` 與減少動態效果 | `base.css`（扣掉 `overlay-scroll`）、`mobile/shell.css` 的 `body`、`mobile/tokens.css` 的減少動態效果 |
| `layout/base.css` | `.container`；`.site-header`、`.site-footer` 與內容之間的距離 | `layout.css`、`mobile/shell.css` |
| `layout/list.css` | `.player-search` 的下方間距；手機 `.player-card__grid` 延伸到螢幕邊緣 | `pages.css`、`mobile/pages.css`、`player-card.css` |
| `layout/player.css` | `[data-panel]` 的排列與間距、桌機資料分頁四欄、`.tabs` 的下方間距；手機的區塊分隔帶、異動紀錄排最後、頁尾讓出分頁導覽的高度 | `pages.css`、`mobile/pages.css` |
| `layout/not-found.css` | `.page-message` 的上下間距 | `layout.css` |
| `states.css` | 不變 | |

`[data-panel]` 的 `display`、`flex-direction` 寫在共用，間距分裝置。手機 `[data-panel]` 的 `padding: 0` 與 header 的 `margin: 0`、`padding: 0` 是還原桌機，刪除。

### 8.2 `pages/`

- `base.j2` 只剩 `<head>` 與骨架，`<header>`、`<footer>` 換成 `site_header(…)`、`site_footer()`；`<html>` 多輸出 `data-mobile-query`。
- `not-found.j2` 改用 `page_message(…)`。
- `player.j2` 由 `page.j2` 改名，內容不變。
- 區塊樣板留在 `pages/player/blocks/`，只改引用路徑。

## 9. build 檢查

新增 `site_builder/render/source_rules.py`，在刪除舊輸出之前執行。一次列出全部違規，每一條寫明檔案、違反什麼、應該放哪裡，然後讓 build 失敗，保留上一次的 `dist/`。放在 build 而不是測試，因為 `tests/` 不進 git，CI 也只跑 build。

| # | 檢查 | 會抓到的錯誤 |
|---|---|---|
| 1 | `components/` 底下是「組/零件/檔案」；組別在 `COMPONENT_GROUPS`；零件名稱不重複；後綴只能是 `.desktop`、`.mobile` | 放錯層、後綴打錯 |
| 2 | `pages/` 只有 `.j2` | 頁面又混入樣式 |
| 3 | 引用符合 4.3：組別方向、裝置、沒有循環、頁面不引用別的頁面 | 基礎零件引用功能零件 |
| 4 | CSS 不可手寫寬度的 media query；有後綴的 CSS 不可再寫 `(--mobile)`、`(--desktop)` | 出現第二個分界 |
| 5 | 色碼只能出現在 `styles/tokens.css` | 散落的顏色 |
| 6 | CSS 選到的 class 必須在樣板、SVG 或 JS 寫出完整名稱；`x--{{ variant }}` 這類組合以前綴辨認。不看 Python：`views/` 的輸出不含 HTML | 改了 HTML、忘了刪樣式 |

第 1、3、4 條另外檢查會無聲失效、或要到刪除舊輸出後才發現的錯誤：不會收進 `style.css` 的 CSS、引用不存在的檔案、打錯的條件（例如 `(--moblie)`）。

第 6 條已用原型對現有程式跑過，只有 `stat-matrix__sub--open` 不通過，原因是 JS 用字串組合，6.2 會改掉。

**抓不到的**，靠 review：分錯組、做了重複的零件、同一個值兩邊都寫、外層零件改了內層的外觀。原本考慮過用程式比對重複宣告，但要自己寫 CSS 解析器，維護成本高於好處，所以不做。

## 10. 讓 agent 遵守

| 層 | 內容 |
|---|---|
| `src/CLAUDE.md` | 一頁以內。編輯 `src/` 時自動讀到：放哪裡的判斷順序（4.2）、引用方向（4.3）、裝置的寫法（5.1、5.3）、零件不決定自己的位置、改完要更新零件目錄 |
| build 檢查 | 第 9 節。違規時訊息直接說該怎麼做 |
| `docs/frontend_components.md` | 零件目錄，已經有。新增零件前先查，避免重複 |

根目錄的 `CLAUDE.md` 第 13 條「手機外觀只寫在 `src/mobile/`」改為指向 `src/CLAUDE.md`，檔案架構一併更新。規則的內容只寫在 `src/CLAUDE.md`，不要兩邊各寫一份。

## 11. 一併修正的 bug

手機打開搜尋列後轉成橫向（寬度超過 768px），排序按鈕看得到但點不了，取消鈕也不見，要轉回直向才能恢復。已實測重現，改版之前就有。

原因是 `player-search.js` 把左側設成 `inert`，換成桌機版面時沒有解除。`player-search.mobile.js` 在離開手機版面時收合，保留已輸入的文字與篩選結果，因為桌機的輸入框看得到它。這個修正單獨一個 commit。

## 12. 產生頁面的 Python

只做已核准的兩項。目的是加新頁面時不必改球員頁與列表頁的程式。

### 12.1 每種頁面一支產生程式

```
site_builder/render/
├── site.py              檢查、載入共用資料、依序呼叫每種頁面、寫 sitemap 與 robots
└── pages/
    ├── common.py        Site、PageUrl、write_page
    ├── player_list.py   現役與退役列表
    ├── player.py        球員頁、逐球紀錄檔
    └── not_found.py     404.html
```

```python
@dataclass(frozen=True)
class PageUrl:
    path: str                    # 相對網站根目錄
    lastmod: datetime.date

def build(site: Site) -> list[PageUrl]:   # 每支都有；404 回傳空清單
```

- `Site` 是所有頁面共用的資料：`env`、輸出資料夾、DB 連線、當季年份、建置時間、球員資料、各角色的成績列、退役球員的 ID。
- `pages/__init__.py` 的 `PAGES` 列出要產生的頁面，順序就是 sitemap 的順序，和現在相同（列表在前、球員在後）。
- 函式只搬移，不改邏輯。

### 12.2 每種頁面有自己的分頁

- `tabs.py` 的 `TABS` 改名 `PLAYER_TABS`，仍是登記分頁與區塊的唯一位置。另外以 `PAGE_TABS` 登記「頁面 → 分頁」：`PartRenderer` 收頁面名稱，`render_panels` 與 `validate_tabs` 都由它查出分頁，所以能渲染的分頁一定檢查過。
- 「數據」與「左右打」選單的選項現在由 `parts.py` 直接讀 `TREND`、`SIDE_FILTER`，兩者只有投手與打者。改為在 `Block` 登記：`stats=TREND`、`sides=SIDE_FILTER`，`parts.py` 不再 import 它們，也不必知道有哪些角色。`Filter.STAT` 沒有 `stats`、`Filter.SIDE` 沒有 `sides` 時，`validate_tabs` 讓 build 失敗。

## 13. 之後怎麼擴充

這些都不在這次範圍，只用來確認架構撐得住。

| 要加什麼 | 要動的地方 |
|---|---|
| 零件 | `components/<組>/<名稱>/`；零件目錄 |
| 一張圖 | `charts/<名稱>.js`；`tabs.py` 的 `CHARTS` |
| 球員頁的區塊 | `tables.py` 的欄位、`views/blocks.py` 的資料、`PLAYER_TABS`；要自訂版面才加 `pages/player/blocks/<key>.j2` |
| 一種頁面 | `pages/<頁>/`、`styles/layout/<頁>.css`、`render/pages/<頁>.py`，再登記到 `PAGES` 與 `urls.py` |

### 13.1 每場比賽的詳細報告

- 有新的對象，所以新增 `components/game/` 組，排在 `player` 旁邊。逐球紀錄、影片、圖表直接沿用 `stats/`。
- 要用分頁時，在 `tabs.py` 的 `PAGE_TABS` 加一筆 `"game"`，`render_panels` 與 build 檢查讀同一份。
- **動工前要先決定**：現在的 DB 只有追蹤球員自己的逐球，沒有整場比分與其他球員，要新增 API 與資料表；約 1.5 萬場，要先決定做哪些場次。
- 逐球紀錄現在要從比賽清單打開。獨立顯示時，`pitch-log` 要增加一個直接畫在頁面上的入口。

### 13.2 數據文件

- 內容取自 `fields/metrics.py`，不另外寫一份說明。
- 公式的 KaTeX 載入目前在 `tooltip.desktop.js`，屆時拆成獨立的公式零件，兩邊共用。

### 13.3 其他國家的球員

零件與頁面樣板沿用，`groups.py` 加一個群組，選單會自動出現。仍寫死台灣的地方要一起改：

- `site.py`（之後的 `render/pages/`）與 `seo.py` 直接使用 `TAIWAN`。
- 頁首副標與 logo 的替代文字。
- `roster.json` 只有 `mlb_id`、`name_tw`，沒有國家。

其餘見 `docs/frontend-followups.md` 2.1。

### 13.4 所有頁面共用一支 CSS

目前 `style.css` 約 101 KB，gzip 後 24 KB，各頁共用快取，不拆。新頁面讓它明顯變大時，可以依 `styles/layout/` 與用到的零件分頁輸出，不必改檔案架構。

## 14. 步驟

每一步都能單獨 build、單獨 revert，通過第 15 節的比對才進下一步。

| # | 內容 | 說明 |
|---|---|---|
| 0 | commit `mobile-redesign` 目前未 commit 的修改 | 由你決定何時 commit。之後以那個版本為基準 |
| 1 | 準備比對工具與基準畫面 | 工具放在 `scripts/`（不進 git） |
| 2 | `assets.py`、`mount.js` 支援後綴與 `(--mobile)`；分界改為單一來源 | 不搬檔案，`mobile` layer 先保留 |
| 3 | 純搬移（附錄 A） | 只改路徑、引用、`data-component` 名稱與提到舊路徑的註解，git 才認得出是改名。附錄 A 標為「併入」的 17 支先改名為 `<零件>.mobile.css`，仍放進 `mobile` layer；要拆的檔案這一步不拆。本機的 `tests/test_pitch_legend.py` 引用 `tooltip.j2`，路徑一起改 |
| 4 | 逐個零件合併 CSS（第 6 節） | 一個零件一個 commit，順序是 `ui`、`stats`、`player`、`shell` |
| 5 | 拆 `styles/`，移除 `mobile` layer | 零件全部合併完，手機才不需要蓋過桌機 |
| 6 | 拆 JS、合併逐球載入流程、class 改名 | `tabs`、`player-search`、`pitch-log`、`pitch-video`、`stat-matrix` |
| 7 | `site-header`、`site-footer`、`page-message`、圖表 CSS | |
| 8 | 7.3 與第 12 節的 Python | |
| 9 | 修正第 11 節的 bug | |
| 10 | 開啟 build 檢查 | 前面都完成後才會通過 |
| 11 | 文件 | `src/CLAUDE.md`、根目錄 `CLAUDE.md`、`frontend_components.md`、`functions_list.md`；`fields.md`、`custom_domain.md`、`frontend-followups.md`、`UNFIXED_BUGS.md` 提到的舊路徑；`frontend-refract.md` 的架構章節改為指向本文件 |

步驟 3 必須和 `assets.py` 的收集規則同一個 commit，否則手機 CSS 會被當成桌機樣式。

## 15. 怎麼確認沒有改壞

**比對範圍**

- 寬度：320、390、768、769、1280。
- 頁面：現役列表、退役列表、404，以及投手（678906）、打者（691907）、投打雙角色（806823）和一位退役球員的所有分頁。
- 狀態：選單、比賽面板、展開一球、翻轉表展開年度與走勢、搜尋列、桌機展開逐球紀錄、表頭說明、影片視窗；按鈕與連結的滑過、按住、鍵盤焦點；減少動態效果。滑過要在兩種裝置都測（5.6）。

**通過條件**

- 截圖逐像素相同。更新時間先固定，動畫結束才截圖。
- 兩種裝置所有元素的 computed style 差異都能解釋，例如沒有外框時的 `border-color`。
- 純搬移的 commit，輸出的 HTML 除了版本號、模組路徑與 `data-component` 名稱以外完全相同。
- 第 12 節完成後，輸出的檔案清單、HTML 與 `sitemap.xml` 完全相同。
- 互動腳本全部通過：面板拖曳、連開兩場、載入失敗重試、換年份、轉橫向。轉橫向要包含「在別的分頁轉、再切回比賽紀錄」，確認逐球紀錄只啟動一次。
- `python -m pytest tests/ --continue-on-collection-errors` 的失敗清單與開始前相同（目前 52 失敗、303 通過、2 錯誤，是 `tests/` 內容過時）。
- 故意違反第 9 節的每一條各一次，確認 build 失敗且訊息看得懂。

電腦上測不到的，完成後請用實機確認：iPhone 與 Android 的影片全螢幕、注音輸入法。

## 16. 風險

| 風險 | 處理 |
|---|---|
| 移除 `mobile` layer 後，共用規則反過來蓋掉手機的值 | 5.6 列出已知的位置；合併完所有零件才移除，並單獨一個 commit |
| 合併 CSS 時把瀏覽器預設當成桌機樣式刪掉 | 5.4 的判斷表；一個零件一個 commit，比對不同就不往下做 |
| 組別的 layer 順序改變了同權重規則的勝負 | 步驟 3 就換成新順序，和合併 CSS 分開驗證 |
| 期間又改了前端 | 步驟 3 搬移後，其他分支的前端改動都會衝突，建議這段時間不要平行開發前端 |

## 17. 我替你做的決定

不同意請在審閱時提出：

1. CSS 依組別分成四個 layer（5.5），外層零件一定蓋得過內層。
2. 分界用 `(--mobile)`、`(--desktop)` 由 build 代入，不直接寫 768（5.2）。
3. `player-card` 不拆出 `player-list`（6.3）。
4. `button--wide` 改為手機專用，刪除桌機那份沒有用到的樣式（6.1）。
5. `tabs` 的圖示樣式獨立成 `icons.mobile.css`（6.4）。
6. `TABS` 改名 `PLAYER_TABS`，之後其他頁面的分頁清單也登記在 `tabs.py`（12.2）。
7. 違反架構規則時 build 失敗（9）。每日自動更新不會因此中斷，只有推上違規的程式碼才會。
8. 不處理會改變畫面的建議，例如統一零星的字級、手機的更新時間補上時區。

## 18. 由實作者決定

- `source_rules.py` 內部怎麼解析 CSS 與引用。
- 步驟 4 同一組內的先後順序。
- 欄寬常數的名稱、`site_header` 等 macro 的參數、`load.js` 的確切介面，只要兩種裝置防止重複載入的行為都保留。

## 附錄 A：檔案對照

`src/` 現有 141 個檔案：96 個改路徑、17 個併入同名零件、5 個拆開、1 個刪除、22 個路徑不變。加上 29 個新檔案，整理後是 147 個。以下省略開頭的 `src/`。

### A.1 改路徑

| 現在 | 之後 |
|---|---|
| `assets/icons/github.svg` | `components/shell/site-footer/github.svg` |
| `assets/icons/search.svg` | `components/player/player-search/search.svg` |
| `assets/icons/tab-advanced.svg` | `components/shell/tabs/icons/advanced.svg` |
| `assets/icons/tab-bio.svg` | `components/shell/tabs/icons/bio.svg` |
| `assets/icons/tab-fielding.svg` | `components/shell/tabs/icons/fielding.svg` |
| `assets/icons/tab-gamelogs.svg` | `components/shell/tabs/icons/gamelogs.svg` |
| `assets/icons/tab-plot.svg` | `components/shell/tabs/icons/plot.svg` |
| `assets/icons/tab-stats.svg` | `components/shell/tabs/icons/stats.svg` |
| `assets/icons/threads.svg` | `components/shell/site-footer/threads.svg` |
| `components/basic/avatar/avatar.css` | `components/ui/avatar/avatar.css` |
| `components/basic/avatar/avatar.j2` | `components/ui/avatar/avatar.j2` |
| `components/basic/avatar/avatar.js` | `components/ui/avatar/avatar.js` |
| `components/basic/button/button.css` | `components/ui/button/button.css` |
| `components/basic/collapse/collapse.css` | `components/ui/collapse/collapse.css` |
| `components/basic/collapse/collapse.js` | `components/ui/collapse/collapse.js` |
| `components/basic/facts/facts.css` | `components/ui/facts/facts.css` |
| `components/basic/facts/facts.j2` | `components/ui/facts/facts.j2` |
| `components/basic/filter-bar/filter-bar.css` | `components/ui/filter-bar/filter-bar.css` |
| `components/basic/filter-bar/filter-bar.j2` | `components/ui/filter-bar/filter-bar.j2` |
| `components/basic/filter-bar/filter-bar.js` | `components/ui/filter-bar/filter-bar.js` |
| `components/basic/section/section.css` | `components/shell/section/section.css` |
| `components/basic/stat-strip/stat-strip.css` | `components/stats/stat-strip/stat-strip.css` |
| `components/basic/stat-strip/stat-strip.j2` | `components/stats/stat-strip/stat-strip.j2` |
| `components/basic/stat-table/stat-table.css` | `components/stats/stat-table/stat-table.desktop.css` |
| `components/basic/stat-table/stat-table.j2` | `components/stats/stat-table/stat-table.desktop.j2` |
| `components/basic/status/status.css` | `components/ui/status/status.css` |
| `components/basic/status/status.j2` | `components/ui/status/status.j2` |
| `components/basic/status/status.js` | `components/ui/status/status.js` |
| `components/basic/tabs/tabs.css` | `components/shell/tabs/tabs.css` |
| `components/basic/tabs/tabs.j2` | `components/shell/tabs/tabs.j2` |
| `components/basic/tabs/tabs.js` | `components/shell/tabs/tabs.js` |
| `components/basic/tag/tag.css` | `components/ui/tag/tag.css` |
| `components/basic/tag/tag.j2` | `components/ui/tag/tag.j2` |
| `components/basic/timeline/timeline.css` | `components/ui/timeline/timeline.css` |
| `components/basic/timeline/timeline.j2` | `components/ui/timeline/timeline.j2` |
| `components/basic/timeline/timeline.js` | `components/ui/timeline/timeline.mobile.js` |
| `components/basic/tooltip/tooltip.css` | `components/ui/tooltip/tooltip.desktop.css` |
| `components/basic/tooltip/tooltip.j2` | `components/ui/tooltip/tooltip.desktop.j2` |
| `components/basic/tooltip/tooltip.js` | `components/ui/tooltip/tooltip.desktop.js` |
| `components/basic/tooltip/zone-diagram.js` | `components/ui/tooltip/zone-diagram.desktop.js` |
| `components/composite/block/block.j2` | `components/shell/block/block.j2` |
| `components/composite/block/block.js` | `components/shell/block/block.js` |
| `components/composite/charts/charts.css` | `components/stats/charts/charts.css` |
| `components/composite/charts/charts.j2` | `components/stats/charts/charts.j2` |
| `components/composite/charts/charts.js` | `components/stats/charts/charts.js` |
| `components/composite/charts/kit/axis.js` | `components/stats/charts/kit/axis.js` |
| `components/composite/charts/kit/legend.js` | `components/stats/charts/kit/legend.js` |
| `components/composite/charts/kit/tooltip.js` | `components/stats/charts/kit/tooltip.js` |
| `components/composite/charts/movement.js` | `components/stats/charts/movement.js` |
| `components/composite/charts/plinko.js` | `components/stats/charts/plinko.js` |
| `components/composite/charts/trend.js` | `components/stats/charts/trend.js` |
| `components/composite/charts/usage.js` | `components/stats/charts/usage.js` |
| `components/composite/menu/menu.css` | `components/shell/menu/menu.css` |
| `components/composite/menu/menu.j2` | `components/shell/menu/menu.j2` |
| `components/composite/menu/menu.js` | `components/shell/menu/menu.mobile.js` |
| `components/composite/next-game/next-game.css` | `components/player/next-game/next-game.css` |
| `components/composite/next-game/next-game.j2` | `components/player/next-game/next-game.j2` |
| `components/composite/pitch-log/pitch-log.css` | `components/stats/pitch-log/pitch-log.desktop.css` |
| `components/composite/pitch-log/pitch-log.js` | `components/stats/pitch-log/pitch-log.desktop.js` |
| `components/composite/pitch-log/table.js` | `components/stats/pitch-log/table.desktop.js` |
| `components/composite/pitch-mix/pitch-mix.css` | `components/stats/pitch-mix/pitch-mix.desktop.css` |
| `components/composite/pitch-mix/pitch-mix.j2` | `components/stats/pitch-mix/pitch-mix.desktop.j2` |
| `components/composite/pitch-video/pitch-video.css` | `components/stats/pitch-video/pitch-video.desktop.css` |
| `components/composite/pitch-video/pitch-video.js` | `components/stats/pitch-video/pitch-video.js` |
| `components/composite/player-card/player-card.css` | `components/player/player-card/player-card.css` |
| `components/composite/player-card/player-card.j2` | `components/player/player-card/player-card.j2` |
| `components/composite/player-card/player-card.js` | `components/player/player-card/player-card.js` |
| `components/composite/player-hero/player-hero.css` | `components/player/player-hero/player-hero.css` |
| `components/composite/player-hero/player-hero.j2` | `components/player/player-hero/player-hero.j2` |
| `components/composite/player-search/player-search.css` | `components/player/player-search/player-search.css` |
| `components/composite/player-search/player-search.j2` | `components/player/player-search/player-search.j2` |
| `components/composite/player-search/player-search.js` | `components/player/player-search/player-search.js` |
| `components/composite/role-switch/role-switch.css` | `components/player/role-switch/role-switch.css` |
| `components/composite/role-switch/role-switch.j2` | `components/player/role-switch/role-switch.j2` |
| `components/composite/role-switch/role-switch.js` | `components/player/role-switch/role-switch.js` |
| `core/pitch-fields.js` | `core/baseball/pitch-fields.js` |
| `core/pitch-results.js` | `core/baseball/pitch-results.js` |
| `core/pitch-types.js` | `core/baseball/pitch-types.js` |
| `core/popover.js` | `core/popover.mobile.js` |
| `mobile/components/pitch-mix/pitch-mix.css` | `components/stats/pitch-mix/pitch-mix.mobile.css` |
| `mobile/components/pitch-mix/pitch-mix.j2` | `components/stats/pitch-mix/pitch-mix.mobile.j2` |
| `mobile/components/pitch-sheet/pitch-sheet.css` | `components/stats/pitch-log/pitch-log.mobile.css` |
| `mobile/components/pitch-sheet/pitch-sheet.js` | `components/stats/pitch-log/pitch-log.mobile.js` |
| `mobile/components/pitch-sheet/player.js` | `components/stats/pitch-video/pitch-video.mobile.js` |
| `mobile/components/sheet/sheet.css` | `components/ui/sheet/sheet.mobile.css` |
| `mobile/components/sheet/sheet.js` | `components/ui/sheet/sheet.mobile.js` |
| `mobile/components/stat-matrix/stat-matrix.css` | `components/stats/stat-matrix/stat-matrix.mobile.css` |
| `mobile/components/stat-matrix/stat-matrix.j2` | `components/stats/stat-matrix/stat-matrix.mobile.j2` |
| `mobile/components/stat-matrix/stat-matrix.js` | `components/stats/stat-matrix/stat-matrix.mobile.js` |
| `mobile/components/stat-rows/stat-rows.css` | `components/stats/stat-rows/stat-rows.mobile.css` |
| `mobile/components/stat-rows/stat-rows.j2` | `components/stats/stat-rows/stat-rows.mobile.j2` |
| `pages/404.j2` | `pages/not-found/not-found.j2` |
| `pages/base.j2` | `pages/base/base.j2` |
| `pages/list.j2` | `pages/list/list.j2` |
| `pages/player/page.j2` | `pages/player/player.j2` |
| `styles/base.css` | `styles/defaults.css` |

### A.2 併入

| 現在 | 之後 |
|---|---|
| `mobile/components/avatar/avatar.css` | `components/ui/avatar/avatar.css` |
| `mobile/components/button/button.css` | `components/ui/button/button.css` |
| `mobile/components/charts/charts.css` | `components/stats/charts/charts.css` |
| `mobile/components/facts/facts.css` | `components/ui/facts/facts.css` |
| `mobile/components/filter-bar/filter-bar.css` | `components/ui/filter-bar/filter-bar.css` |
| `mobile/components/menu/menu.css` | `components/shell/menu/menu.css` |
| `mobile/components/next-game/next-game.css` | `components/player/next-game/next-game.css` |
| `mobile/components/player-card/player-card.css` | `components/player/player-card/player-card.css` |
| `mobile/components/player-hero/player-hero.css` | `components/player/player-hero/player-hero.css` |
| `mobile/components/player-search/player-search.css` | `components/player/player-search/player-search.css` |
| `mobile/components/role-switch/role-switch.css` | `components/player/role-switch/role-switch.css` |
| `mobile/components/section/section.css` | `components/shell/section/section.css` |
| `mobile/components/stat-strip/stat-strip.css` | `components/stats/stat-strip/stat-strip.css` |
| `mobile/components/status/status.css` | `components/ui/status/status.css` |
| `mobile/components/tabs/tabs.css` | `components/shell/tabs/tabs.css` |
| `mobile/components/tag/tag.css` | `components/ui/tag/tag.css` |
| `mobile/components/timeline/timeline.css` | `components/ui/timeline/timeline.css` |

### A.3 拆開、刪除

| 現在 | 去向 |
|---|---|
| `styles/layout.css` | `styles/layout/base.css`、`site-header.css`、`site-footer.css`、`page-message.css`、`styles/layout/not-found.css` |
| `styles/pages.css`、`mobile/pages.css` | `styles/layout/list.css`、`styles/layout/player.css` |
| `mobile/shell.css` | `styles/layout/base.css`、`styles/defaults.css`、`site-header.css`、`site-footer.css` |
| `mobile/tokens.css` | `styles/tokens.css`、`styles/defaults.css` |
| `components/composite/block/block.css` | 刪除，規則併入 `section.css` |

### A.4 新檔案

- `CLAUDE.md`
- `components/player/player-search/player-search.mobile.js`
- `components/shell/page-message/page-message.css`
- `components/shell/page-message/page-message.j2`
- `components/shell/site-footer/site-footer.css`
- `components/shell/site-footer/site-footer.j2`
- `components/shell/site-header/site-header.css`
- `components/shell/site-header/site-header.j2`
- `components/shell/tabs/icons.mobile.css`
- `components/shell/tabs/tabs.mobile.js`
- `components/stats/charts/kit/axis.css`
- `components/stats/charts/kit/legend.css`
- `components/stats/charts/kit/tooltip.css`
- `components/stats/charts/movement.css`
- `components/stats/charts/plinko.css`
- `components/stats/charts/trend.css`
- `components/stats/charts/usage.css`
- `components/stats/pitch-log/list.mobile.js`
- `components/stats/pitch-log/load.js`
- `components/stats/pitch-log/zone.mobile.js`
- `components/stats/pitch-video/pitch-video.desktop.js`
- `components/stats/pitch-video/pitch-video.mobile.css`
- `components/stats/stat-matrix/plot.mobile.js`
- `components/ui/sticky-head/sticky-head.mobile.css`
- `components/ui/overlay-scroll/overlay-scroll.desktop.css`
- `styles/layout/base.css`
- `styles/layout/list.css`
- `styles/layout/not-found.css`
- `styles/layout/player.css`

### A.5 路徑不變

- `assets/favicon.png`
- `assets/logo.svg`
- `core/boot.js`
- `core/dom.js`
- `core/format.js`
- `core/idle.js`
- `core/main.js`
- `core/motion.js`
- `core/mount.js`
- `core/net.js`
- `core/state.js`
- `data/roster.json`
- `pages/player/blocks/arsenal.desktop.j2`
- `pages/player/blocks/arsenal.mobile.j2`
- `pages/player/blocks/career.j2`
- `pages/player/blocks/gamelogs.desktop.j2`
- `pages/player/blocks/gamelogs.mobile.j2`
- `pages/player/blocks/next_game.j2`
- `pages/player/blocks/profile.j2`
- `pages/player/blocks/transactions.j2`
- `styles/states.css`
- `styles/tokens.css`
