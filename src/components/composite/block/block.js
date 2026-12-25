/**
 * 區塊：依裝置與年份取得內容、掛進外框、套用篩選。區塊不知道自己在哪一頁。
 *
 * 內容不是在外框裡的 <template data-layout>，就是另一個檔案。檔案的網址寫在外框的設定裡
 * （render/parts.py 產生），JS 不自行組路徑：
 *   {years: {"2026": {levels, desktop, mobile} 或 {levels, shared} 或 {levels, data}}}
 *
 * 換下來的內容留在記憶體（views），切回來時展開狀態與圖表都還在。
 * 圖表區塊的內容是 JSON，以 charts-update 事件交給 charts 零件畫。
 */
import { applyFilters, readFilters, setOptions } from "../../basic/filter-bar/filter-bar.js";
import { LOADING_DELAY, createStatus } from "../../basic/status/status.js";
import { readJson } from "../../../core/dom.js";
import { whenIdle } from "../../../core/idle.js";
import { mountAll, preload, reloadPage } from "../../../core/mount.js";
import { fetchJson, fetchOnce } from "../../../core/net.js";
import { inRole, isActive, onChange, state } from "../../../core/state.js";

/** HTML 片段來自本站 build 的輸出，內容已由 Jinja 轉義。 */
function fetchTemplate(url) {
    return fetchOnce(url, async (response) => {
        const template = document.createElement("template");
        template.innerHTML = await response.text();
        return template;
    });
}

/** 回傳 {template} 或 {data}。config 是外框的設定，沒有逐年內容時為 null。 */
async function loadPart(root, config, { layout, year }) {
    if (!config) return { template: root.querySelector(`template[data-layout="${layout}"]`) };
    const source = config.years[year];
    if (source.data) return { data: await fetchJson(source.data) };
    return { template: await fetchTemplate(source[layout] ?? source.shared) };
}

export function mount(root) {
    const body = root.querySelector(".section__body");
    const filterBar = root.querySelector('[data-component~="filter-bar"]');
    const chartFrame = root.querySelector('template[data-layout="charts"]');
    const config = readJson("config", root);
    const views = new Map();        // 版面與年份 -> {el, data}
    let shown = null;               // 目前掛在外框裡的 key

    const target = () => ({ layout: state.layout, year: readFilters(filterBar).year });
    // 圖表兩種裝置共用一份內容，但畫法不同，所以各自保留
    const keyOf = ({ layout, year }) => `${layout}/${year ?? ""}`;

    function updateLevels() {
        const { year, stat } = readFilters(filterBar);
        const { levels, levelsByStat } = config.years[year];
        setOptions(filterBar, "level", levelsByStat?.[stat] ?? levels);
    }

    function applyTo(view) {
        const filters = readFilters(filterBar);
        if (!chartFrame) {
            applyFilters(view.el, filters);
            return;
        }
        view.el.dispatchEvent(new CustomEvent("charts-update", {
            detail: {
                data: view.data,
                level: filters.level,
                field: config.stats?.find((field) => field.key === filters.stat),
                compact: state.layout === "mobile",
            },
        }));
    }

    function createView({ template, data }, layout) {
        const holder = document.createElement("div");
        holder.append((chartFrame ?? template).content.cloneNode(true));
        const el = chartFrame ? holder.firstElementChild : holder;
        // 內容屬於哪種裝置，core/mount.js 依它決定啟動哪些模組
        el.dataset.layout = layout;
        return { el, data };
    }

    async function attach(key, view) {
        body.replaceChildren(view.el);
        body.style.removeProperty("--block-height");
        shown = key;
        // 篩選先套用，未選取的層級不會閃一下；圖表要等 charts 啟動才收得到事件
        if (!chartFrame) applyTo(view);
        const complete = await mountAll(view.el);
        if (shown !== key) return;
        if (chartFrame) applyTo(view);
        // 內容已經在畫面上，只是少了互動或圖表，所以保留內容、在上方提示
        if (!complete) {
            body.prepend(createStatus("部分功能載入失敗", { compact: true, onRetry: reloadPage }));
        }
    }

    function showStatus(el) {
        body.style.setProperty("--block-height", `${body.offsetHeight}px`);
        body.replaceChildren(el);
        shown = null;
    }

    async function show() {
        const wanted = target();
        const key = keyOf(wanted);
        if (shown === key) {
            // 換了年份又在載入完成前換回來：選單的層級已經變過，要重新套用
            applyTo(views.get(key));
            return;
        }
        const isCurrent = () => keyOf(target()) === key;

        let view = views.get(key);
        if (!view) {
            const timer = setTimeout(() => {
                if (isCurrent()) showStatus(createStatus("載入中"));
            }, LOADING_DELAY);
            try {
                view = views.get(key) ?? createView(await loadPart(root, config, wanted), wanted.layout);
            } catch {
                if (isCurrent()) showStatus(createStatus("載入失敗", { onRetry: show }));
                return;
            } finally {
                clearTimeout(timer);
            }
            // 同一份內容可能同時被要求兩次，以先完成的為準
            if (views.has(key)) view = views.get(key);
            else views.set(key, view);
        }
        // 等待期間又換了年份或裝置：較晚回來的舊內容不顯示
        if (isCurrent() && shown !== key) await attach(key, view);
    }

    /** 閒置時先下載最新一年與它的零件；點到分頁才掛進頁面。同一個網址只抓一次，可重複呼叫。 */
    async function warmUp() {
        if (!config) return;
        await whenIdle();
        if (!inRole(root)) return;
        try {
            const { template } = await loadPart(root, config, target());
            await preload((chartFrame ?? template).content);
        } catch {
            // 預載失敗不影響使用：真正要顯示時會再抓，並顯示重試按鈕
        }
    }

    root.addEventListener("filter-change", ({ detail }) => {
        if (detail.name === "year" || detail.name === "stat") updateLevels();
        if (detail.name === "year") show();
        // 新年份還在下載時，畫面上是舊年份，不套用新年份的選擇；掛上時會套用
        else if (shown === keyOf(target())) applyTo(views.get(shown));
    });

    onChange(() => {
        if (isActive(root)) show();
        warmUp();
    });
    if (isActive(root)) show();
    warmUp();
}
