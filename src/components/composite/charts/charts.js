/**
 * 圖表：收到 charts-update 事件時，畫出目前層級的每張圖。
 * 每張圖是一支 <name>.js，只實作 render(el, data, options)，回傳清理函式：
 *   data     該層級、該圖表的資料
 *   options  {width, compact, field}；compact 為手機尺寸，field 是「數據」選單選到的欄位
 * 需要外部套件的圖另外匯出 loadLibrary()。
 */
import { createStatus } from "../../basic/status/status.js";
import { STAGE, addIdleTask } from "../../../core/idle.js";
import { reloadPage } from "../../../core/mount.js";

const loadChart = (name) => import(`./${name}.js`);
const itemsIn = (root) => [...root.querySelectorAll("[data-chart]")];

/** 閒置時先下載每張圖的模組，並排入外部套件。 */
export async function preload(root) {
    for (const { dataset } of itemsIn(root)) {
        const { loadLibrary } = await loadChart(dataset.chart);
        if (!loadLibrary) continue;
        let done = false;
        addIdleTask(STAGE.LIBRARY, {
            pending: () => !done,
            run: async () => {
                await loadLibrary();
                done = true;
            },
        });
    }
}

export function mount(root) {
    const cleanups = new Map();
    let latest = null;

    async function draw(item, detail) {
        const { chart: name, empty } = item.dataset;
        const layer = detail.data[detail.level] ?? {};
        const canvas = item.querySelector(".charts__canvas");
        const reset = () => {
            cleanups.get(name)?.();
            cleanups.delete(name);
        };

        // 鍵不存在：這個角色沒有這張圖；沒有任何層級時仍要顯示空狀態
        item.hidden = detail.level !== "" && !(name in layer);
        if (item.hidden) return;

        const showStatus = (status) => {
            reset();
            canvas.replaceChildren(status);
        };
        if (!layer[name]) {
            showStatus(createStatus(empty));
            return;
        }
        let retry = reloadPage;
        try {
            const module = await loadChart(name);
            // 模組已經有了：之後失敗的是外部套件，重畫就會再下載
            retry = () => draw(item, detail);
            await module.loadLibrary?.();
            // 等待期間又換了篩選，由後面那次來畫
            if (detail !== latest) return;
            reset();
            canvas.replaceChildren();
            cleanups.set(name, module.render(canvas, layer[name], {
                width: canvas.clientWidth,
                compact: detail.compact,
                field: detail.field,
            }));
        } catch (error) {
            if (detail !== latest) return;
            console.error(`圖表 ${name} 載入失敗`, error);
            showStatus(createStatus("圖表載入失敗", { onRetry: retry }));
        }
    }

    root.addEventListener("charts-update", ({ detail }) => {
        const unchanged = latest && ["data", "level", "field", "compact"]
            .every((key) => latest[key] === detail[key]);
        // 切回已經畫好的圖，不重畫
        if (unchanged) return;
        latest = detail;
        for (const item of itemsIn(root)) draw(item, detail);
    });
}
