/**
 * 逐球紀錄。root 是桌機的比賽表格，每場比賽的 .pitch-log 帶 data-src。
 * 按下的瞬間就開始抓，展開時顯示；不預載，一季上百場而多數人只看幾場。
 */
import { mountAll } from "../../../core/mount.js";
import { openVideo } from "../pitch-video/pitch-video.desktop.js";
import { prefetch, showPitches } from "./load.js";
import { buildTable } from "./table.desktop.js";

const ITEM = "[data-collapse-item]";

function logOf(item) {
    return item?.querySelector(".pitch-log[data-src]");
}

/** 收合後再展開時沿用已畫好的表格；data-state 記住每一場載入到哪裡。 */
async function render(log) {
    if (log.dataset.state) return;
    log.dataset.state = "loading";
    const drawn = await showPitches(log, log.dataset.src, (pitches) => {
        log.innerHTML = buildTable(pitches);
        mountAll(log);
    }, { compact: true, onRetry: () => render(log) });
    if (drawn) log.dataset.state = "done";
    else delete log.dataset.state;
}

export function mount(root) {
    root.addEventListener("pointerdown", (event) => {
        const log = logOf(event.target.closest(ITEM));
        if (log) prefetch(log.dataset.src);
    });
    root.addEventListener("collapse-open", (event) => render(logOf(event.target)));
    root.addEventListener("click", (event) => {
        const button = event.target.closest(".pitch-log__play");
        if (button) openVideo(button.dataset);
    });
}
