/**
 * 逐球紀錄。root 是比賽清單（表格或卡片），每場比賽的 .pitch-log 帶 data-src。
 * 展開時顯示；畫面內的場次閒置時先抓好，按下的瞬間若還沒抓就立刻抓。
 */
import { fetchJson } from "../../../core/load-part.js";
import { whenIdle } from "../../../core/idle.js";
import { mountAll } from "../../../core/mount.js";
import { LOADING_DELAY, createStatus } from "../../basic/status/status.js";
import { buildTable } from "./table.js";
import { openVideo } from "./video.js";

const ITEM = "[data-collapse-item]";
// 預載同時最多幾個請求，不佔滿連線
const CONCURRENCY = 6;

const queue = [];
let active = 0;

/** 預載失敗時不處理：展開時會再抓一次，並顯示錯誤。 */
function runQueue() {
    while (active < CONCURRENCY && queue.length) {
        active++;
        fetchJson(queue.shift()).catch(() => {}).finally(() => {
            active--;
            runQueue();
        });
    }
}

function logOf(item) {
    return item?.querySelector(".pitch-log[data-src]");
}

async function render(log) {
    if (log.dataset.state) return;
    log.dataset.state = "loading";
    const request = fetchJson(log.dataset.src);
    // 已預載完成時這個計時器會先被取消，不會閃過載入中
    const timer = setTimeout(() => {
        log.replaceChildren(createStatus("載入逐球資料中", { compact: true }));
    }, LOADING_DELAY);
    try {
        const pitches = await request;
        log.innerHTML = buildTable(pitches);
        log.dataset.state = "done";
        mountAll(log);
    } catch {
        delete log.dataset.state;
        log.replaceChildren(createStatus("逐球資料載入失敗", {
            compact: true,
            onRetry: () => render(log),
        }));
    } finally {
        clearTimeout(timer);
    }
}

export function mount(root) {
    const observer = new IntersectionObserver((entries) => {
        const logs = entries.filter((entry) => entry.isIntersecting).map((entry) => {
            observer.unobserve(entry.target);
            return logOf(entry.target);
        });
        if (!logs.length) return;
        whenIdle().then(() => {
            queue.push(...logs.map((log) => log.dataset.src));
            runQueue();
        });
    });
    for (const item of root.querySelectorAll(ITEM)) observer.observe(item);

    root.addEventListener("pointerdown", (event) => {
        const log = logOf(event.target.closest(ITEM));
        if (log) fetchJson(log.dataset.src).catch(() => {});
    });
    root.addEventListener("collapse-open", (event) => render(logOf(event.target)));
    root.addEventListener("click", (event) => {
        const button = event.target.closest(".pitch-log__play");
        if (button) openVideo(button.dataset);
    });
}
