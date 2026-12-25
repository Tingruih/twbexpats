/**
 * 一球的影片：按鈕點下去直接進全螢幕播放器，離開全螢幕就回到原本的那一球。
 *
 * 瀏覽器只在點擊當下允許進全螢幕，而大部分的球要先查詢才知道影片網址，
 * 所以展開那一球時就呼叫 prepareVideo，點擊時不必再等。
 */
import { hasFullscreenVideo } from "../../../core/popover.mobile.js";
import { findVideo, videoAttributes } from "./pitch-video.js";

const BUTTON = ".pitch-video__button";
// 開始播放到進入全螢幕的等待時間（毫秒）：iPhone 的 playing 事件可能比全螢幕狀態早，留時間給進場動畫
const FULLSCREEN_WAIT = 1000;

const LABEL = {
    ready: "看這一球的影片",
    loading: "影片載入中",
    missing: "這一球沒有影片",
    failed: "影片載入失敗，點一下重試",
};

function setLabel(button, name) {
    button.textContent = LABEL[name];
    button.disabled = name === "loading" || name === "missing";
}

/** 播放按鈕；沒有影片來源時是空字串。pitch 是逐球資料的一球。 */
export function videoButton(pitch) {
    const source = videoAttributes(pitch);
    return source
        ? `<div class="pitch-video__slot"><button type="button" class="pitch-video__button" ${source}>${LABEL.ready}</button></div>`
        : "";
}

/** 查好影片網址，存在 data-src。查詢失敗時丟出錯誤，按鈕維持原樣。 */
async function findSource(button) {
    const src = await findVideo(button.dataset);
    if (src) button.dataset.src = src;
    else setLabel(button, "missing");
}

/** 移除影片，按鈕恢復可以點的狀態。 */
function closeVideo(video, label = "ready") {
    if (!video.isConnected) return;
    const button = video.previousElementSibling;
    video.remove();
    setLabel(button, label);
    button.hidden = false;
}

function play(button) {
    // 不可加 playsInline：iPhone 不支援 requestFullscreen，靠沒有這個屬性的影片一播放就進全螢幕
    const video = Object.assign(document.createElement("video"), {
        className: "pitch-video__inline pitch-video__inline--waiting", controls: true, src: button.dataset.src,
    });
    video.addEventListener("fullscreenchange", () => {
        if (document.fullscreenElement !== video) closeVideo(video);
    });
    video.addEventListener("webkitendfullscreen", () => closeVideo(video));   // iPhone
    video.addEventListener("error", () => {
        closeVideo(video, "failed");
        // 直接從資料帶來的網址可能已經失效，重試時改用 play_id 查詢
        delete button.dataset.src;
        delete button.dataset.video;
    });
    // 已經在播放卻沒有進全螢幕（瀏覽器拒絕或不支援）：只剩這個方法看得到，在按鈕的位置播放
    video.addEventListener("playing", () => setTimeout(() => {
        if (!video.isConnected || hasFullscreenVideo(video.parentElement)) return;
        video.classList.remove("pitch-video__inline--waiting");
        button.hidden = true;
    }, FULLSCREEN_WAIT), { once: true });

    // iPhone 載入完才進全螢幕。這段時間影片是透明的，畫面上只有按鈕的「影片載入中」
    setLabel(button, "loading");
    button.after(video);
    video.play().catch(({ name }) => {
        // 查詢網址花太久，瀏覽器不再把播放算在那次點擊上。網址已經查好，再點一次就能播放
        if (name === "NotAllowedError") closeVideo(video);
    });
    if (document.fullscreenEnabled) video.requestFullscreen().catch(() => {});
}

/** 停止 container 裡的影片並恢復按鈕。收合或關閉面板後，載入中的不可再跳出全螢幕，播放中的不可繼續出聲。 */
export function stopVideos(container) {
    container.querySelectorAll(".pitch-video__inline").forEach((video) => closeVideo(video));
}

/** 先查好 container 裡的影片；查詢失敗不處理，點擊時會再查一次。 */
export function prepareVideo(container) {
    const button = container.querySelector(BUTTON);
    if (button) findSource(button).catch(() => {});
}

/** 點到播放按鈕時播放；target 是點擊的元素，不是播放按鈕時不做事。 */
export async function playVideo(target) {
    const button = target.closest(BUTTON);
    if (!button) return;
    if (!button.dataset.src) {
        setLabel(button, "loading");
        try {
            await findSource(button);
        } catch {
            setLabel(button, "failed");
            return;
        }
        if (!button.dataset.src) return;    // 這一球沒有影片
        setLabel(button, "ready");
        if (!button.offsetParent) return;   // 等待期間已經收合或關閉面板
    }
    play(button);
}
