/**
 * 閒置工作的佇列：頁面載入完成後，趁瀏覽器閒置依序處理，一次一項。
 * 先依階段、同階段依加入順序（區塊依登記表的順序加入）。
 */
export const STAGE = {
    TEMPLATE: 0,    // 把頁面內的歷年表格掛進隱藏的分頁
    PART: 1,        // 下載最新一年的逐年內容與它的零件
    LIBRARY: 2,     // 外部套件；檔案最大而且多半已有快取，排最後
};

const tasks = [];
const failed = new Set();
let running = false;

const requestIdle = window.requestIdleCallback
    // timeout：一直沒有空檔時最晚也會執行
    ? (callback) => requestIdleCallback(callback, { timeout: 2000 })
    : (callback) => setTimeout(callback, 50);   // Safari 不支援 requestIdleCallback

const loaded = new Promise((resolve) => {
    if (document.readyState === "complete") resolve();
    else window.addEventListener("load", resolve, { once: true });
});

/** 頁面載入完成且瀏覽器閒置時完成。 */
export async function whenIdle() {
    await loaded;
    await new Promise(requestIdle);
}

/**
 * 加入一項工作。pending() 回傳現在是否需要做（例如只處理目前的角色與裝置），
 * run() 執行。失敗的工作略過，等 refreshIdle 再試。
 */
export function addIdleTask(stage, { pending, run }) {
    tasks.push({ stage, pending, run });
    tasks.sort((a, b) => a.stage - b.stage);
    drain();
}

/** 狀態改變後重新檢查所有工作。 */
export function refreshIdle() {
    failed.clear();
    drain();
}

async function drain() {
    if (running) return;
    running = true;
    for (;;) {
        await whenIdle();
        const task = tasks.find((item) => !failed.has(item) && item.pending());
        if (!task) break;
        try {
            await task.run();
        } catch {
            // 預載失敗不影響使用：真正要顯示時會再抓，並顯示重試按鈕
            failed.add(task);
        }
        // 做完仍然 pending 代表這項工作現在做不到，避免無限重試
        if (task.pending()) failed.add(task);
    }
    running = false;
}
