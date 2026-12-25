/**
 * 手機的單場比賽面板：點一場比賽，由底部滑出該場數據與逐球紀錄（list.mobile.js）。
 * root 是比賽清單（stat-rows），每場的 data-src 是逐球資料的網址，空字串代表沒有。
 */
import { slide } from "../../../core/motion.js";
import { mountAll } from "../../../core/mount.js";
import { createStatus } from "../../ui/status/status.js";
import { playVideo, prepareVideo } from "../pitch-video/pitch-video.mobile.js";
import { detailHtml, hasTracking, logHtml } from "./list.mobile.js";
import { prefetch, showPitches } from "./load.js";

let sheet = null;       // 所有年份的清單共用一個，第一次打開時才建立
let pitches = [];       // 面板目前顯示的比賽

/** 沒有進全螢幕、留在原地播放的影片，收合或關閉面板後不可繼續出聲。 */
function pauseVideos(container) {
    container.querySelectorAll("video").forEach((video) => video.pause());
}

function togglePitch(button) {
    const open = button.getAttribute("aria-expanded") !== "true";
    let detail = button.nextElementSibling;
    if (!detail) {
        // 外層只給 slide 改變高度：內距在內層，收合時才會真的縮到 0
        detail = document.createElement("div");
        detail.hidden = true;
        detail.innerHTML = `<div class="pitch-log__detail">${detailHtml(pitches[button.dataset.index])}</div>`;
        button.after(detail);
        prepareVideo(detail);
    }
    if (!open) pauseVideos(detail);
    button.setAttribute("aria-expanded", String(open));
    slide(detail, open);
}

function createSheet() {
    const el = document.createElement("div");
    el.className = "pitch-log__sheet";
    el.dataset.component = "sheet";
    el.popover = "auto";
    el.setAttribute("role", "dialog");
    el.tabIndex = -1;
    el.innerHTML = '<header class="pitch-log__head" data-sheet-handle><div class="pitch-log__title"></div>'
        + '<button type="button" class="pitch-log__close">關閉</button></header><div class="pitch-log__body"></div>';
    el.addEventListener("click", ({ target }) => {
        const pitch = target.closest(".pitch-log__pitch");
        if (pitch) togglePitch(pitch);
        else if (target.closest(".pitch-log__close")) el.hidePopover();
        else playVideo(target);
    });
    el.addEventListener("toggle", ({ newState }) => {
        if (newState === "closed") pauseVideos(el);
    });
    document.body.append(el);
    mountAll(el);
    return el;
}

function showLog(src, log) {
    if (!src) {
        log.replaceChildren(createStatus("這場比賽沒有逐球紀錄"));
        return;
    }
    showPitches(log, src, (loaded) => {
        pitches = loaded;
        const tracked = hasTracking(pitches);
        log.innerHTML = logHtml(pitches, tracked);
        log.classList.toggle("pitch-log__list--basic", !tracked);
    }, {
        onRetry: () => showLog(src, log),
        // 改看另一場時，這一場的清單會被換掉
        isCurrent: () => log.isConnected,
    });
}

function open(item) {
    sheet ??= createSheet();
    const lead = item.querySelector(".stat-rows__lead");
    sheet.querySelector(".pitch-log__title").replaceChildren(lead.cloneNode(true));
    sheet.setAttribute("aria-label", lead.querySelector("b").textContent.trim());
    const log = document.createElement("div");
    log.className = "pitch-log__list";
    const body = sheet.querySelector(".pitch-log__body");
    body.replaceChildren(item.querySelector(".stat-rows__grid").cloneNode(true), log);
    sheet.showPopover();
    body.scrollTop = 0;
    sheet.focus({ preventScroll: true });
    showLog(item.dataset.src, log);
}

export function mount(root) {
    // 按下的瞬間就開始抓，面板滑上來時通常已經到了
    root.addEventListener("pointerdown", ({ target }) => {
        const src = target.closest(".stat-rows__item")?.dataset.src;
        if (src) prefetch(src);
    });
    root.addEventListener("click", ({ target }) => {
        const item = target.closest(".stat-rows__row")?.closest(".stat-rows__item");
        if (item) open(item);
    });
}
