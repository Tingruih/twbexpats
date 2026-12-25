# 前端檔案架構整理：資料夾代表功能，後綴代表裝置

日期：2026-12-25
狀態：待審閱
範圍：`src/`，以及 `site_builder/render/` 中負責收集與渲染 `src/` 的部分

## 1. 為什麼做

擁有者要的是「檔案功能分工與架構完全乾淨」：看到檔名就知道它做什麼、用在哪裡，要改一個東西只需要去一個地方。

手機改版之後，現況離這個目標有三個根本問題，都不是搬動 `src/mobile/` 就能解決的：

1. **「裝置」有四種寫法**：`src/mobile/` 資料夾、`.mobile.j2`／`.desktop.j2` 後綴、手寫的寬度 media query、macro 名稱（`as_table`／`as_bars`）。
2. **「共用」CSS 其實不共用**：18 個有手機外觀的零件，共用檔的 840 個宣告中約 296 個（35%）在手機被改掉，比例最高的是 `section` 80%、`tabs` 75%、`stat-strip` 73%。手機的 712 個宣告中約 165 個（23%）只是把桌機樣式還原成 `none`、`0`、`auto`。數字由腳本以「同一個 class、同類屬性」比對，是近似值。
3. **HTML 和它的樣式分開放**：
   - header、footer 的 HTML 在 `pages/base.j2`，樣式在 `styles/layout.css` 與 `mobile/shell.css`。
   - 分頁圖示在 `assets/icons/`，它們的 class 由 `tabs` 的樣式控制。
   - 四張圖的 JS 各自一支，樣式卻全在一支 369 行的 `charts.css`。

## 2. 目標、不做、失敗條件

**目標**

- 一個功能的所有檔案在同一個資料夾。
- 裝置差異只有一種寫法：檔名後綴。
- 每個樣式值只寫一次，不再「先寫桌機、再由手機還原」。
- 規則由 build 檢查，違反時直接失敗，不靠記憶。

**不做**

- 不改任何畫面、文字、數據、網址。唯一的例外是第 9 節列出的一個 bug。
- 不改 `site_builder/` 的數據計算、資料庫與欄位定義。
- 不搬 `src/data/roster.json`：它是 Python 的輸入，日常會直接編輯，路徑也寫在 `build.py` 與文件裡。
- 不引入打包工具、CSS 前處理器或框架。

**怎樣算失敗**

- 任何一頁在任何一種裝置的畫面和整理前不同。
- 規則有例外，需要靠註解說明「這個檔案比較特別」。
- 整理完後，加一個功能要動的地方比現在多。

## 3. 考慮過的做法

| | A. 功能優先＋裝置後綴 | B. 三棵對稱的樹 `shared/`、`desktop/`、`mobile/` | C. 混合：共用零件的手機外觀搬到零件旁，其餘留在 `src/mobile/` |
|---|---|---|---|
| 改一個零件 | 一個資料夾 | 最多三個地方 | 一個資料夾 |
| 裝置的寫法 | 一種 | 一種 | 仍有三種 |
| 手機要還原桌機樣式 | 不用 | 不用 | 要 |
| 找出所有手機檔 | 搜 `*.mobile.*` | 一個資料夾 | 兩處 |
| 搬動量 | 大，且要拆 CSS | 大，且要拆 CSS | 小 |

**建議採用 A**，擁有者看過比較後要求先寫成文件審閱。B 看起來整齊，但這次手機改版中，18 個有手機外觀的零件有 10 個同時改了共用檔，拆成三棵樹會一直跨資料夾。C 只搬位置，第 1 節的問題 2、3 都還在。

## 4. 規則

### 4.1 資料夾代表功能，後綴代表裝置

| 檔名 | 意思 |
|---|---|
| `tabs.css`、`tabs.js`、`tabs.j2` | 兩種裝置都用 |
| `tabs.desktop.css` … | 只有桌機用 |
| `tabs.mobile.css` … | 只有手機用 |

- 樣板、CSS、JS 都適用，沒有例外。只在一種裝置出現的零件，它的每個檔案都有後綴，例如 `stat-table.desktop.j2`、`stat-matrix.mobile.j2`。
- 零件的主檔與資料夾同名。只給主檔用的輔助檔自己取名，後綴規則相同，例如 `pitch-log/table.desktop.js`、`charts/kit/legend.js`。
- 沒有內容的檔案不建立。
- 用後綴而不是在每個零件裡再開 `desktop/`、`mobile/` 資料夾：那樣會多出幾十個只有一支檔案的資料夾，編輯器裡也會同時開著三個 `tabs.css`。

**同一個零件，還是兩個零件？** 看功能是否相同，不看 HTML 是否相同：

- 功能相同、HTML 不同 → 同一個資料夾，樣板各有後綴。`pitch-mix` 的桌機是表格、手機是色條，都是「各球數配球比例」。
- 是兩種不同的外觀，各自能用在多種資料 → 兩個零件。桌機的 `stat-table` 對應手機的 `stat-matrix` 與 `stat-rows` 兩種排法，不是一對一。

### 4.2 每個值只寫一次

共用檔只放兩種裝置**完全相同**的值；不同的值各寫在自己的檔案。以 `stat-strip` 的標籤為例：

```css
/* 現在：stat-strip.css */
.stat-strip__label { margin-top: 0.1rem; font-size: 0.65rem; text-transform: uppercase; color: var(--text-2); }
/* 現在：mobile/components/stat-strip/stat-strip.css，顏色重複，letter-spacing 是在還原桌機 */
.stat-strip .stat-strip__label { margin: 2px 0 0; font-size: var(--text-note); letter-spacing: 0; color: var(--text-2); }
```

```css
/* 之後：stat-strip.css */
.stat-strip__label { text-transform: uppercase; color: var(--text-2); }
/* 之後：stat-strip.desktop.css */
.stat-strip__label { margin-top: 0.1rem; font-size: 0.65rem; }
/* 之後：stat-strip.mobile.css */
.stat-strip__label { margin-top: 2px; font-size: var(--text-note); }
```

- 只在一種裝置出現的變體（例如只有桌機表格用的 `tag--home`）放進該裝置的檔案。
- 手機目前有還原的 `:hover` 移到桌機檔；沒有還原的留在共用檔，因為手機點擊後也會短暫套用，移走就會改變畫面。
- 桌機的值不會進到手機，所以不再需要「手機蓋過桌機」的 `mobile` layer。

### 4.3 HTML 和它的樣式、行為放在一起

- header、footer 成為零件 `site-header`、`site-footer`；`pages/base/base.j2` 只剩 `<head>` 與骨架。
- 頁面是一個資料夾：樣板，加上「零件在這一頁的位置」的 CSS。`styles/pages.css` 依頁面拆開。
- 圖示跟著使用它的零件。`assets/` 只放原樣輸出、有自己網址的檔案（logo、favicon）。
- 每張圖、每個圖表工具的 CSS 與同名的 JS 放在一起。

### 4.4 引用只有一個方向

```
pages → components/composite → components/basic → domain → core
```

- 右邊的不能引用左邊的；同一層可以互相引用。`styles/`、`assets/` 不引用任何人。
- 桌機檔不能引用手機檔，反之亦然；共用檔不能引用有後綴的檔案。依裝置選哪一份，只由 `render/parts.py`（樣板）、`render/assets.py`（CSS）與 `core/mount.js`（JS）決定。
- `core/` 是網站怎麼運作，不認識棒球；球種、投球結果、逐球欄位的定義放 `domain/`。

以腳本把附錄 A 的新路徑套上這些規則，現有的 `import`／`include`／`extends` 沒有任何衝突。唯一的反向依賴是 `stat-rows` 以字串指定零件，見 7.4。

### 4.5 外層不改零件的外觀

頁面與外層零件只決定位置與大小。需要不同外觀時，在零件裡加變體。現在有兩處違反，一併處理：

| 位置 | 處理 |
|---|---|
| `player-card` 改 `.tag` 的字級、字重 | 併入變體 `tag--small` 的手機樣式 |
| `stat-matrix` 改表頭裡 `.tag` 的外觀 | 新增 `tag` 的變體 |

`collapse--open` 這類狀態 class 是零件的公開介面，其他零件可以依它改變自己的外觀。

`pitch-log` 放大比賽標題（`.stat-rows__lead`）的字級、`pitch-mix` 調整 `stat-table` 的欄寬，都屬於大小，保留。

### 4.6 來源只有一份的值

| 值 | 現在 | 之後 |
|---|---|---|
| 手機分界 768px | `assets.py`、`boot.js`、`state.js`、`styles/pages.css` 四處 | `constants.py` 的 `MOBILE_QUERY`。CSS 由 `assets.py` 包上；JS 從 `<html data-mobile-query>` 讀取，由 `base.j2` 輸出 |
| 動畫曲線 | `mobile/tokens.css` 的 `--glide`、`motion.js` 的 `GLIDE` | 只在 `styles/tokens.css`，`motion.js` 讀 CSS 變數 |
| 落點圖的外框寬度 44 吋 | `pitch-sheet.js` 與 `pitch-sheet.css` | 由 JS 以 CSS 變數帶入 |

## 5. 目標結構

```
src/
├── pages/                          一頁一個資料夾：樣板＋零件在這一頁的位置
│   ├── base/                       base.j2 與 .container
│   ├── list/                       列表頁，現役與退役共用
│   ├── not-found/                  404
│   └── player/                     player.j2、player*.css
│       └── blocks/                 <key>.j2，或 <key>.desktop.j2＋<key>.mobile.j2
├── components/
│   ├── basic/                      一種外觀，換一份資料就能用在別處
│   └── composite/                  一個功能
├── domain/                         pitch-types.js、pitch-results.js、pitch-fields.js
├── core/                           boot、main、mount、state、net、idle、dom、format、motion、popover.mobile
├── styles/                         全站
│   ├── tokens.css                  兩種裝置共用的變數；色碼只寫在 tokens*.css
│   ├── tokens.mobile.css           手機的對齊線、字級、間距，以及只有手機用的顏色
│   ├── defaults.css                盒模型、內文、標題、連結、捲軸（原 base.css）
│   ├── defaults.mobile.css         點擊時的反白、減少動態效果
│   └── states.css                  [hidden] 等必須壓過零件的狀態
├── assets/                         logo.svg、favicon.png
└── data/roster.json                不動
```

`styles/base.css` 改名為 `defaults.css`，避免和 `pages/base/base.css` 同名。

### 5.1 基礎零件

欄位是整理後的檔案；`—` 代表沒有。

| 零件 | 共用 | 只有桌機 | 只有手機 |
|---|---|---|---|
| `avatar` | j2、css、js | css | css |
| `button` | css | css | css |
| `collapse` | css、js | css（箭頭） | — |
| `facts` | j2、css | css | css |
| `filter-bar` | j2、css、js | css | css |
| `overlay-scroll`（新） | — | css，取自 `styles/base.css` | — |
| `section` | css | css | css |
| `sheet` | — | — | css、js |
| `stat-matrix` | — | — | j2、css、js |
| `stat-rows` | — | — | j2、css |
| `stat-strip` | j2、css | css | css |
| `stat-table` | — | j2、css | — |
| `status` | j2、css、js | css | css |
| `tag` | j2、css | css | css |
| `timeline` | j2、css | css | css、js（顯示更多） |
| `tooltip` | — | j2、css、js、`zone-diagram.js` | — |

### 5.2 複合零件

| 零件 | 共用 | 只有桌機 | 只有手機 |
|---|---|---|---|
| `block` | j2、css、js | — | — |
| `charts` | j2、css、js；`usage`、`movement`、`plinko`、`trend` 各自的 js、css；`kit/` 的 `axis`、`legend`、`tooltip` 各自的 js、css | css，依上述檔名 | css，依上述檔名 |
| `menu` | j2、css | css | css、js |
| `next-game` | j2、css | css | css |
| `pitch-log` | `load.js`（抓資料、載入中、失敗重試） | js、css、`table.js` | js、css（原 `pitch-sheet`） |
| `pitch-mix` | — | j2、css（表格） | j2、css（色條） |
| `pitch-video` | js（查網址、按鈕屬性） | js、css（視窗） | js、css（全螢幕，原 `pitch-sheet/player.js`） |
| `player-card` | j2、css、js | css | css |
| `player-hero` | j2、css | css | css |
| `player-search` | j2、css、js（搜尋）、`search.svg` | css | css、js（展開與取消） |
| `role-switch` | j2、css、js | css | css |
| `site-footer`（新） | j2、css、`threads.svg`、`github.svg` | css | css |
| `site-header`（新） | j2、css | css | css |
| `tabs`（由 basic 移來） | j2、css、js、`icons/` | css | css、js（捲動時收起、圖示動畫） |

`tabs` 改列複合零件：它的圖示、名稱與狀態都是球員頁專用，換一份資料不能用，符合「一個功能」的定義。其餘零件的分類不變。

## 6. 檔案去向

路徑改變的檔案列在附錄 A。以下是內容要拆開的檔案：

| 現在 | 之後 |
|---|---|
| `styles/layout.css`、`mobile/shell.css` | `.container` → `pages/base/base.*.css`；`.site-header*`、`.brand*` → `site-header`；`.site-footer*` → `site-footer`；`.page-message*` → `pages/not-found/not-found.css`；點擊反白 → `styles/defaults.mobile.css` |
| `styles/pages.css`、`mobile/pages.css` | `.player-search` → `pages/list/list.*.css`；其餘 → `pages/player/player*.css` |
| `styles/base.css` | `.overlay-scroll` → `basic/overlay-scroll/`；其餘 → `styles/defaults.css` |
| `mobile/tokens.css` | 變數 → `styles/tokens.mobile.css`；`--glide` → `styles/tokens.css`，因為兩種裝置的 JS 動畫都用它；減少動態效果 → `styles/defaults.mobile.css` |
| `pages/base.j2` | header → `site-header.j2`；footer → `site-footer.j2`；其餘 → `pages/base/base.j2` |
| 18 個零件的 `X.css` | `X.css`＋`X.desktop.css` |
| `charts.css`、手機的 `charts.css` | 依每張圖、每個工具拆開（5.2） |
| `tabs.js`、`player-search.js` | 共用行為留在原檔，手機行為移到 `.mobile.js` |
| `pitch-video.js`、`pitch-video.css` | 查網址留在 `pitch-video.js`；視窗的行為與樣式 → `.desktop.*` |
| `pitch-log.js`、`pitch-sheet.js` | 相同的「按下就先抓、超過 300ms 顯示載入中、失敗可重試」→ `pitch-log/load.js`；其餘各自留在 `.desktop.js`、`.mobile.js` |
| `pitch-sheet.css` | 影片按鈕與播放器 → `pitch-video.mobile.css`；其餘 → `pitch-log.mobile.css` |

class 改名，JS、CSS 與文件同步修改：

| 現在 | 之後 |
|---|---|
| `pitch-sheet` | `pitch-log__sheet` |
| `pitch-sheet__log` | `pitch-log__list` |
| 其餘 `pitch-sheet__*` | `pitch-log__*`。與桌機的 `__play`、`__text`、`__last` 不重複 |
| `pitch-sheet__video` | `pitch-video__button` |
| `pitch-sheet__player` | `pitch-video__inline`（桌機的 `__player` 是視窗外框，不同東西） |
| `pitch-mix-bars`、`pitch-mix-bars__*` | `pitch-mix`、`pitch-mix__*` |
| `brand` | `site-header__brand` |
| `brand__*` | `site-header__*` |

promo 用到的 class 都不在改名範圍內。

## 7. build 與執行

### 7.1 `render/assets.py`

- 依檔名判斷裝置。`.mobile.css` 包上 `@media (max-width: 768px)`，`.desktop.css` 包上 `@media not all and (max-width: 768px)`；兩者剛好互補，任何寬度都只會符合一個。
- layer 變成 `tokens, defaults, basic, composite, pages, states`，移除 `mobile`。同一層內依路徑排序，零件的順序是共用、桌機、手機。
- `components()` 改為回傳 `{零件: {"all": 路徑, "desktop": 路徑, "mobile": 路徑}}`，沒有的不列。
- `preload_modules()` 一併回傳裝置，樣板輸出 `<link rel="modulepreload" media="…">`，只預載目前裝置的檔案。已在 Chromium 確認有效；不支援 `media` 的瀏覽器會兩份都下載，功能不受影響。

### 7.2 `core/mount.js`

- 啟動與預載零件時，載入 `all` 與該裝置的模組。已啟動的紀錄改為「元素＋模組」，同一個模組只啟動一次。
- **裝置看元素最近的 `data-layout`，不是直接看目前的螢幕。** `<html>` 上已經有這個屬性；`block.js` 掛上內容時，也在那份內容標上它所屬的版面。還沒掛進頁面的內容（預載時）用 `state.layout`。
  - 原因：不在目前分頁的區塊，換裝置後舊版面的內容仍留在頁面上，要等點到那個分頁才換掉。只看螢幕的話，會把手機的 `pitch-log` 啟動在桌機表格上。
- 裝置改變時，`main.js` 對整頁再執行一次 `mountAll`，補上另一種裝置的模組。
- 已啟動的模組不會卸載。所以裝置專用的 JS 離開該裝置時，要收掉自己留下的狀態，例如關閉面板。

### 7.3 `render/parts.py`

- 表格零件的樣板路徑統一為 `components/basic/<零件>/<零件>.<裝置>.j2`，兩種裝置走同一行程式。
- 要不要把列轉成「一年一欄」，改看表格的第一欄是不是年度，不再看它是不是 `Matrix`。現在用 `Block(table=…)` 登記非年度的 `Matrix` 會在 build 中途丟出 `KeyError: 'year'`。
- `views/rows.py::timeline()` 改名為 `year_columns()`，不再和 `timeline` 零件混淆。

### 7.4 其他

- `stat-rows.j2` 不再寫死要打開哪個零件，由 `gamelogs.mobile.j2` 傳入。現在基礎零件裡寫著 `pitch-sheet`，是反向依賴。
- `stat-rows.j2` 的欄寬計算移到 Python，數字改成有來源說明的常數。
- 違反「零件根元素不設外距」的 `stat-matrix`、`stat-rows`、`player-card`、`facts`，改用 `section` 提供的 `--bleed` 或移到頁面的 CSS。

## 8. build 檢查

新增 `site_builder/render/source_rules.py`，在刪除舊輸出之前執行。一次列出所有違規與檔案位置，然後讓 build 失敗。放在 build 而不是測試，因為 `tests/` 不進 git，CI 也只跑 build。

| # | 檢查 | 會抓到的錯誤 |
|---|---|---|
| 1 | 檔名符合 4.1；同名零件不可同時出現在 `basic` 與 `composite` | 後綴打錯，手機樣式跑到桌機 |
| 2 | 引用方向符合 4.4 | 共用檔引用手機檔 |
| 3 | 同一資料夾、同名的檔案之間（`X.css` 與 `X.<裝置>.css`），同一個選擇器的同一屬性不可兩邊都寫；`margin` 與 `margin-top` 視為同一屬性。只比對相同條件下的規則，`prefers-reduced-motion` 裡的不和外面的比 | 又開始「先寫再還原」 |
| 4 | 同名的桌機檔與手機檔，同一個選擇器不可有完全相同的宣告 | 該放共用檔的值寫了兩次 |
| 5 | CSS 選到的 class 必須有樣板、SVG、JS 或 Python 輸出 | 改了 HTML、忘了改樣式 |
| 6 | CSS 不可手寫寬度 media query；色碼只能出現在 `styles/tokens*.css` | 第二個分界、散落的顏色 |

第 5 條要求 class 名稱在程式裡寫完整。現在只有 `stat-matrix.js` 用 `${SUB}--open` 組字串，在步驟 8 改掉；樣板的 `x--{{ variant }}` 由檢查程式辨認。

抓不到的：以標籤或屬性選取的孤兒樣式、選擇器寫法不同但選到同一元素的重複。這些靠 review。

## 9. 一併修正的 bug

手機把搜尋列打開後轉成橫向（寬度超過 768px），排序按鈕看得到但點不了，取消鈕也不見，要轉回直向才能恢復。已實測重現，手機改版之前就有。

原因是 `player-search.js` 把左側設成 `inert`，換成桌機版面時沒有解除。拆出 `player-search.mobile.js` 時依 7.2 的規則，在離開手機版面時收合。這個修正單獨一個 commit。

## 10. 步驟

每一步都能單獨 build、單獨 revert，並通過第 11 節的比對才進下一步。

| # | 內容 | 說明 |
|---|---|---|
| 0 | 合併 `frontend-refract` | 需要你先在那邊 commit。內容上只有 `avatar.j2`、`avatar.js` 的頭像修正是這裡沒有的；`movement.js`、`pitch-mix.j2` 可能有小衝突，以這裡的版本為準 |
| 1 | 準備比對工具與基準畫面 | 工具放在 `scripts/`（不進 git） |
| 2 | `assets.py`、`mount.js` 支援後綴；分界改為單一來源 | 不搬檔案。`mobile` layer 先保留 |
| 3 | 純搬移（附錄 A） | 只改路徑、引用、`data-component` 名稱與提到舊路徑的註解，git 才認得出是改名。第 6 節要拆的檔案這一步還不拆。`*.mobile.css` 仍放進 `mobile` layer。本機的 `tests/test_pitch_legend.py` 引用 `tooltip.j2`，路徑一起改 |
| 4 | 逐個零件拆 CSS | 一個零件一個 commit |
| 5 | 移除 `mobile` layer | 全部拆完，手機才不需要蓋過桌機 |
| 6 | 拆 `tabs`、`player-search`、`pitch-video` 的 JS，合併 `pitch-log` 的載入流程，class 改名 | |
| 7 | `site-header`、`site-footer`、各頁 CSS、圖表 CSS | |
| 8 | `parts.py` 與 7.4 的項目 | |
| 9 | 修正第 9 節的 bug | |
| 10 | 開啟 build 檢查 | 前面都完成後才會通過 |
| 11 | 更新文件 | `CLAUDE.md` 規則 8、13 與檔案架構、`frontend_components.md`、`functions_list.md`；`frontend-refract.md` 第 9、11 節改為指向本文件；其他文件中提到的舊路徑 |

步驟 3 必須和 `assets.py` 的收集規則同一個 commit，否則手機 CSS 會被當成桌機樣式。

## 11. 怎麼確認沒有改壞

**比對範圍**

- 寬度：320、390、768、769、1280。
- 頁面：現役列表、退役列表、404，以及投手（678906）、打者（691907）、投打雙角色（806823）和一位退役球員的所有分頁。
- 狀態：選單、比賽面板、展開一球、翻轉表展開年度與走勢、搜尋列、桌機展開逐球紀錄、表頭說明、影片視窗；按鈕與連結的滑過、按住、鍵盤焦點；減少動態效果。

**通過條件**

- 截圖逐像素相同。更新時間先固定，動畫等到結束才截圖。
- 兩種裝置所有元素的 computed style 差異都能解釋，例如沒有外框時的 `border-color`。
- 純搬移的 commit，輸出的 HTML 除了版本號、模組路徑與 `data-component` 名稱以外完全相同。
- 互動腳本全部通過：面板拖曳、連開兩場、載入失敗重試、換年份、轉橫向。轉橫向要包含「在別的分頁轉、再切回比賽紀錄」，確認逐球紀錄只啟動一次。
- `python -m pytest tests/` 的失敗清單與開始前相同（目前 52 失敗、2 錯誤，是 `tests/` 內容過時）。

電腦上測不到的，完成後請用實機確認：iPhone 與 Android 的影片全螢幕、注音輸入法。

## 12. 風險

| 風險 | 處理 |
|---|---|
| 檔案變多，一個零件最多三支 CSS | 接受。換到的是每支檔案只講一件事 |
| 移除 `mobile` layer 後，手機樣式之間改由 `basic → composite → pages` 的順序與選擇器權重決定勝負 | 拆完所有零件才移除，並單獨一個 commit |
| 拆 CSS 時判斷錯誤 | 一個零件一個 commit，比對不同就不往下做 |
| 期間其他分支也在改前端 | 步驟 0 先合併；步驟 3 搬移後，其他分支的前端改動都會衝突，建議這段時間不要平行開發前端 |

## 13. 我替你做的決定

請特別確認這幾項，不同意就在審閱時提出：

1. `tabs` 由 basic 移到 composite（5.2）。
2. `pitch-sheet` 併入 `pitch-log`，不再是獨立零件（4.1、6）。
3. 棒球定義另立 `domain/`，不留在 `core/`（4.4）。
4. 檢查放在 build，違反就無法部署（8）。
5. 不處理 review 報告裡會改變畫面的建議：統一零星的字級、手機的更新時間補上時區。

## 14. 由實作者決定

- `source_rules.py` 內部怎麼解析 CSS。
- 第 4 步拆零件的先後順序。
- 新增的 `tag` 變體名稱、欄寬常數的名稱與位置。
- `site_header`、`site_footer` macro 的參數。
- `pitch-log/load.js` 的介面。桌機以每場的 `data-state` 防止重複載入，手機以「面板是否還在看這一場」丟棄過期的結果，兩種行為都要保留。

## 附錄 A：路徑改變的檔案

`src/` 目前有 141 個檔案：64 個改路徑（下表，省略開頭的 `src/`），4 個拆開後消失（`styles/layout.css`、`styles/pages.css`、`mobile/shell.css`、`mobile/pages.css`，見第 6 節），73 個路徑不變。

| 現在 | 之後 |
|---|---|
| `assets/icons/github.svg` | `components/composite/site-footer/github.svg` |
| `assets/icons/search.svg` | `components/composite/player-search/search.svg` |
| `assets/icons/tab-advanced.svg` | `components/composite/tabs/icons/advanced.svg` |
| `assets/icons/tab-bio.svg` | `components/composite/tabs/icons/bio.svg` |
| `assets/icons/tab-fielding.svg` | `components/composite/tabs/icons/fielding.svg` |
| `assets/icons/tab-gamelogs.svg` | `components/composite/tabs/icons/gamelogs.svg` |
| `assets/icons/tab-plot.svg` | `components/composite/tabs/icons/plot.svg` |
| `assets/icons/tab-stats.svg` | `components/composite/tabs/icons/stats.svg` |
| `assets/icons/threads.svg` | `components/composite/site-footer/threads.svg` |
| `components/basic/stat-table/stat-table.css` | `components/basic/stat-table/stat-table.desktop.css` |
| `components/basic/stat-table/stat-table.j2` | `components/basic/stat-table/stat-table.desktop.j2` |
| `components/basic/tabs/tabs.css` | `components/composite/tabs/tabs.css` |
| `components/basic/tabs/tabs.j2` | `components/composite/tabs/tabs.j2` |
| `components/basic/tabs/tabs.js` | `components/composite/tabs/tabs.js` |
| `components/basic/timeline/timeline.js` | `components/basic/timeline/timeline.mobile.js` |
| `components/basic/tooltip/tooltip.css` | `components/basic/tooltip/tooltip.desktop.css` |
| `components/basic/tooltip/tooltip.j2` | `components/basic/tooltip/tooltip.desktop.j2` |
| `components/basic/tooltip/tooltip.js` | `components/basic/tooltip/tooltip.desktop.js` |
| `components/basic/tooltip/zone-diagram.js` | `components/basic/tooltip/zone-diagram.desktop.js` |
| `components/composite/menu/menu.js` | `components/composite/menu/menu.mobile.js` |
| `components/composite/pitch-log/pitch-log.css` | `components/composite/pitch-log/pitch-log.desktop.css` |
| `components/composite/pitch-log/pitch-log.js` | `components/composite/pitch-log/pitch-log.desktop.js` |
| `components/composite/pitch-log/table.js` | `components/composite/pitch-log/table.desktop.js` |
| `components/composite/pitch-mix/pitch-mix.css` | `components/composite/pitch-mix/pitch-mix.desktop.css` |
| `components/composite/pitch-mix/pitch-mix.j2` | `components/composite/pitch-mix/pitch-mix.desktop.j2` |
| `core/pitch-fields.js` | `domain/pitch-fields.js` |
| `core/pitch-results.js` | `domain/pitch-results.js` |
| `core/pitch-types.js` | `domain/pitch-types.js` |
| `core/popover.js` | `core/popover.mobile.js` |
| `mobile/components/avatar/avatar.css` | `components/basic/avatar/avatar.mobile.css` |
| `mobile/components/button/button.css` | `components/basic/button/button.mobile.css` |
| `mobile/components/charts/charts.css` | `components/composite/charts/charts.mobile.css` |
| `mobile/components/facts/facts.css` | `components/basic/facts/facts.mobile.css` |
| `mobile/components/filter-bar/filter-bar.css` | `components/basic/filter-bar/filter-bar.mobile.css` |
| `mobile/components/menu/menu.css` | `components/composite/menu/menu.mobile.css` |
| `mobile/components/next-game/next-game.css` | `components/composite/next-game/next-game.mobile.css` |
| `mobile/components/pitch-mix/pitch-mix.css` | `components/composite/pitch-mix/pitch-mix.mobile.css` |
| `mobile/components/pitch-mix/pitch-mix.j2` | `components/composite/pitch-mix/pitch-mix.mobile.j2` |
| `mobile/components/pitch-sheet/pitch-sheet.css` | `components/composite/pitch-log/pitch-log.mobile.css` |
| `mobile/components/pitch-sheet/pitch-sheet.js` | `components/composite/pitch-log/pitch-log.mobile.js` |
| `mobile/components/pitch-sheet/player.js` | `components/composite/pitch-video/pitch-video.mobile.js` |
| `mobile/components/player-card/player-card.css` | `components/composite/player-card/player-card.mobile.css` |
| `mobile/components/player-hero/player-hero.css` | `components/composite/player-hero/player-hero.mobile.css` |
| `mobile/components/player-search/player-search.css` | `components/composite/player-search/player-search.mobile.css` |
| `mobile/components/role-switch/role-switch.css` | `components/composite/role-switch/role-switch.mobile.css` |
| `mobile/components/section/section.css` | `components/basic/section/section.mobile.css` |
| `mobile/components/sheet/sheet.css` | `components/basic/sheet/sheet.mobile.css` |
| `mobile/components/sheet/sheet.js` | `components/basic/sheet/sheet.mobile.js` |
| `mobile/components/stat-matrix/stat-matrix.css` | `components/basic/stat-matrix/stat-matrix.mobile.css` |
| `mobile/components/stat-matrix/stat-matrix.j2` | `components/basic/stat-matrix/stat-matrix.mobile.j2` |
| `mobile/components/stat-matrix/stat-matrix.js` | `components/basic/stat-matrix/stat-matrix.mobile.js` |
| `mobile/components/stat-rows/stat-rows.css` | `components/basic/stat-rows/stat-rows.mobile.css` |
| `mobile/components/stat-rows/stat-rows.j2` | `components/basic/stat-rows/stat-rows.mobile.j2` |
| `mobile/components/stat-strip/stat-strip.css` | `components/basic/stat-strip/stat-strip.mobile.css` |
| `mobile/components/status/status.css` | `components/basic/status/status.mobile.css` |
| `mobile/components/tabs/tabs.css` | `components/composite/tabs/tabs.mobile.css` |
| `mobile/components/tag/tag.css` | `components/basic/tag/tag.mobile.css` |
| `mobile/components/timeline/timeline.css` | `components/basic/timeline/timeline.mobile.css` |
| `mobile/tokens.css` | `styles/tokens.mobile.css` |
| `pages/404.j2` | `pages/not-found/not-found.j2` |
| `pages/base.j2` | `pages/base/base.j2` |
| `pages/list.j2` | `pages/list/list.j2` |
| `pages/player/page.j2` | `pages/player/player.j2` |
| `styles/base.css` | `styles/defaults.css` |
