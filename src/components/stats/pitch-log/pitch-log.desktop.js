/**
 * 逐球紀錄。root 是桌機的比賽表格，每場比賽的 .pitch-log 帶 data-src。
 * 按下的瞬間就開始抓，展開時顯示；不預載，一季上百場而多數人只看幾場。
 */
import { mountAll } from "../../../core/mount.js";
import { fetchJson } from "../../../core/net.js";
import { LOADING_DELAY, createStatus } from "../../ui/status/status.js";
import { buildTable } from "./table.desktop.js";
import { openVideo } from "../pitch-video/pitch-video.js";

const ITEM = "[data-collapse-item]";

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
