# 前端重構 — 後續項目

日期：2026-12-24
來源：從 `docs/frontend-refract.md` 初稿移出的項目，以及審查時發現的問題。

這裡的項目**都不屬於前端架構重構**。每一項都可以獨立進行，動工前需另外確認範圍。

---

## 1. 獨立任務

### 1.1 圖表資料改在 build 時計算

現在 Plinko 與位移圖的資料由 `stats/` 的 `compute_*_statcast()` 產生，同步時寫入 `season_stats.stat_json`，約佔該欄位總量的一半（初稿數字，未重新量測）。跨層級合計與走勢圖則已經是 build 時計算。

改為全部在 build 時由 `game_logs.pitches_json` 計算：

- 好處：改圖表格式後只需跑 `build`；`stats/` 不再匯入 `graph/`，恢復 `CLAUDE.md` 規定的單向依賴。
- 不需要回補程式：`refresh` 會重算並覆寫 `statcast`，舊資料自然消失。
- 必須沿用現行篩選條件（排除季後賽、`filter_known_pitch_events`、位移圖取樣上限），結果應與舊值相同。
- 代價：build 時間增加，需量測前後差異。

未納入重構的原因：會動到數據計算與資料庫內容。

### 1.2 退役球員網址合併

現役球員在 `/player/<id>/`，退役球員在 `/retired/player/<id>/`。球員在兩者之間轉換時網址會改變，舊網址變成 404。

建議統一為 `/player/<id>/`，現有的退役網址（`dist` 中 77 個）保留轉址頁。需同步處理 canonical、sitemap 與 JSON-LD。

未納入重構的原因：改的是對外網址，與前端架構無關。重構後的片段檔放在 `data/parts/`，不受此項影響。

### 1.3 手機 UI 重新設計

重構只把現有手機版面原樣搬到新架構。重構完成後，改手機版面只需要動該區塊的 `.mobile.j2`、`tables.py` 的手機欄位清單與零件的手機樣式。

設計時要決定的事：

- 歷年表格的呈現方式。現在一年一張卡片，難以跨年比較。初稿曾提議改為可橫向滑動的表格並固定年度欄，未採用。
- 欄位說明在手機卡片上完全看不到。說明框目前只支援滑鼠，要支援觸控與鍵盤。

---

## 2. 擴充功能的備註

重構文檔第 12 節列出每項要新增哪些檔案。以下是動工時需要的補充資訊。

### 2.1 其他國家的球員

- `groups.py` 目前只有文案與 SEO。加入第二個國家時，再補上名冊路徑、網址前綴、時區。台灣的前綴維持為空，現有網址不變。
- `roster.py` 的國家隊關鍵字（`chinese taipei`）需改為依群組決定。
- 樣板改用 `player.local_name`，由 `views/` 對應；資料庫欄位 `name_tw` 是否改名屆時決定。
- 比賽時間：`api/schedule.py` 目前存入 UTC+8 文字，需改存 UTC，顯示時再轉換。
- 球員頁網址不含國家，MLB ID 不會重複。
- 首頁需要連往其他國家的入口。

### 2.2 一週出賽報告

- 對象是**過去 7 天內所有有出賽的球員**，不是單一球員。內容草案見 `docs/feature/specs/2026-07-05-recents-page-design.md`。
- 該草案第 8 節的檔案位置依舊架構撰寫，動工時改用 `render/tabs.py`、`views/` 與 `data/parts/recents/`。
- 「與球季基準比較」需要同一組整理函式能接受任意範圍的逐球清單。重構文檔 5.1 已規定這一點，不需要另做範圍物件。
- AA 與 A+ 沒有投球追蹤資料。區塊與圖表必須能回報沒有資料，不能假設欄位存在。

### 2.3 數據計算說明文檔

- 名稱、說明、公式由 `fields/metrics.py` 產生，計算細節的來源是 `docs/fields.md`。
- 需決定兩者的分工，避免同一段說明維護兩份。

### 2.4 走勢圖的層級鍵

`graph/season_trend.py` 的輸出以層級的顯示文字為鍵（例如 `A(Adv)`），其他地方用 tier key。目前在同一年內不會衝突，要跨年合併時需改用 tier key。

---

## 3. 審查時發現的問題

以下由閱讀程式碼發現，尚未在瀏覽器重現。既有的 bug 清單在 `docs/bugs/UNFIXED_BUGS.md`，其中 #5（桌機分頁無法用鍵盤操作）、#6（兩份 DOM）、#38（`!important`）會由重構解決。

| 位置 | 問題 | 處理時機 |
|---|---|---|
| `src/templates/tabs/tab_advanced.j2:276` | `Straight%` 的欄位說明在正式站顯示「中出率 這怎麼翻譯」 | 可以立刻單獨修正；最晚在建立 `metrics.py` 時 |
| `src/static/js/gamelogs.js:60`、`mobile/m-gamelogs.js:31` | 用層級篩選收起逐球紀錄後，箭頭仍停在展開狀態 | 重構步驟 5，由 `collapse` 處理 |
| `src/static/js/mobile/m-tabs.js:98` | 手機直接開啟 `?tab=gamelogs` 時，分頁事件早於監聽者註冊，逐球預載不會觸發 | 重構步驟 3 |
| `src/static/js/avatar-fallback.js:11` | 失敗處理在 `DOMContentLoaded` 才註冊，頭像若更早載入失敗，不會換成備援圖 | 重構步驟 3，由 `avatar` 處理 |
| `src/static/js/katex-lazy.js` | 手機版沒有任何公式，仍會下載 KaTeX | 重構步驟 4，由 `tooltip` 處理 |
| `promo/capture/scenes.py:86` | 使用的 `#sort-bar` 在樣板中已不存在 | 重構步驟 8 |
