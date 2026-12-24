/**
 * 一球的影片：按鈕點下去直接進全螢幕播放器，離開全螢幕就回到原本的那一球。
 *
 * 瀏覽器只在點擊當下允許進全螢幕，而大部分的球要先查詢才知道影片網址，
 * 所以展開那一球時就呼叫 prepareVideo，點擊時不必再等。
 */
import { findVideo } from "../../../components/composite/pitch-video/pitch-video.js";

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

/** 播放按鈕；沒有影片來源時是空字串。source 是 data-* 屬性。 */
export function videoButton(source) {
    return source ? `<button type="button" class="pitch-sheet__video" ${source}>${LABEL.ready}</button>` : "";
}

/** 先查好影片網址，存在 data-src。查詢失敗時丟出錯誤，按鈕維持原樣，點擊時再查一次。 */
export async function prepareVideo(button) {
    const src = await findVideo(button.dataset);
    if (src) button.dataset.src = src;
    else setLabel(button, "missing");
}

function play(button) {
    // 不可加 playsInline：iPhone 不支援 requestFullscreen，靠沒有這個屬性的影片一播放就進全螢幕
    const video = Object.assign(document.createElement("video"), {
        className: "pitch-sheet__player", controls: true, src: button.dataset.src,
    });
    const close = (label = "ready") => {
        if (!video.isConnected) return;
        video.remove();
        setLabel(button, label);
        button.hidden = false;
    };
    video.addEventListener("fullscreenchange", () => {
        if (document.fullscreenElement !== video) close();
    });
    video.addEventListener("webkitendfullscreen", () => close());   // iPhone
    video.addEventListener("error", () => {
        close("failed");
        // 直接從資料帶來的網址可能已經失效，重試時改用 play_id 查詢
        delete button.dataset.src;
        delete button.dataset.video;
    });

    // 影片放在按鈕的位置；瀏覽器拒絕全螢幕或自動播放時，就在這裡用內建的控制列播放
    button.hidden = true;
    button.after(video);
    video.play().catch(() => {});
    if (document.fullscreenEnabled) video.requestFullscreen().catch(() => {});
}

export async function playVideo(button) {
    if (!button.dataset.src) {
        setLabel(button, "loading");
        try {
            await prepareVideo(button);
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
