/**
 * 區塊：依裝置與年份取得內容、掛進外框、套用篩選。區塊不知道自己在哪一頁。
 *
 * 換下來的內容留在記憶體（views），切回來時展開狀態與圖表都還在。
 * 圖表區塊的內容是 JSON，以 charts-update 事件交給 charts 零件畫。
 */
import { applyFilters, readFilters, setOptions } from "../../basic/filter-bar/filter-bar.js";
import { createStatus } from "../../basic/status/status.js";
import { readJson } from "../../../core/dom.js";
import { STAGE, addIdleTask } from "../../../core/idle.js";
import { loadPart } from "../../../core/load-part.js";
import { mountAll, preload } from "../../../core/mount.js";
import { inRole, isActive, onChange, state } from "../../../core/state.js";

// 一般連線下小檔案會在這之前完成，不會看到載入中
const LOADING_DELAY = 300;

export function mount(root) {
    const body = root.querySelector(".section__body");
    const filterBar = root.querySelector('[data-component~="filter-bar"]');
    const chartFrame = root.querySelector('template[data-layout="charts"]');
    const config = readJson("config", root);
    const views = new Map();        // 版面與年份 -> {el, data}
    const preloaded = new Set();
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

    function createView({ template, data }) {
        const el = document.createElement("div");
        el.append((chartFrame ?? template).content.cloneNode(true));
        return { el: chartFrame ? el.firstElementChild : el, data };
    }

    async function attach(key, view) {
        body.replaceChildren(view.el);
        body.style.removeProperty("--block-height");
        shown = key;
        // 篩選先套用，未選取的層級不會閃一下；圖表要等 charts 啟動才收得到事件
        if (!chartFrame) applyTo(view);
        await mountAll(view.el);
        if (chartFrame && shown === key) applyTo(view);
    }

    function showStatus(el) {
        body.style.setProperty("--block-height", `${body.offsetHeight}px`);
        body.replaceChildren(el);
        shown = null;
    }

    async function show() {
        const wanted = target();
        const key = keyOf(wanted);
        if (shown === key) return;
        const isCurrent = () => keyOf(target()) === key;

        let view = views.get(key);
        if (!view) {
            const timer = setTimeout(() => {
                if (isCurrent()) showStatus(createStatus("載入中"));
            }, LOADING_DELAY);
            try {
                view = views.get(key) ?? createView(await loadPart(root, config, wanted));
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

    root.addEventListener("filter-change", ({ detail }) => {
        if (detail.name === "year" || detail.name === "stat") updateLevels();
        if (detail.name === "year") show();
        else if (views.has(shown)) applyTo(views.get(shown));
    });

    onChange(() => {
        if (isActive(root)) show();
    });
    if (isActive(root)) show();

    if (!config) {
        addIdleTask(STAGE.TEMPLATE, {
            pending: () => inRole(root) && shown !== keyOf(target()),
            run: show,
        });
        return;
    }
    addIdleTask(STAGE.PART, {
        pending: () => inRole(root) && !preloaded.has(keyOf(target())),
        // 只下載與解析，點到分頁時才掛進頁面，避免 DOM 變大
        run: async () => {
            const wanted = target();
            const { template } = await loadPart(root, config, wanted);
            await preload((chartFrame ?? template).content);
            preloaded.add(keyOf(wanted));
        },
    });
}
