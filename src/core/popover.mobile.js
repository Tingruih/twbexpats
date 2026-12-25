/** 手機 popover（底部面板、選單）共用的行為。開關本身由瀏覽器處理。 */
import { onChange, state } from "./state.js";

/**
 * 離開全螢幕後，等手機轉回直向再判斷版面（毫秒）。
 * Android 播放橫式影片時會自動轉成橫向，離開時先送出 fullscreenchange，畫面才轉回來。
 */
const ROTATE_BACK = 600;

/** container 裡有沒有正在全螢幕播放的影片。 */
export function hasFullscreenVideo(container) {
    // iPhone 不支援 fullscreenElement，全螢幕的狀態在影片自己身上
    return container.contains(document.fullscreenElement)
        || [...container.querySelectorAll("video")].some((video) => video.webkitDisplayingFullscreen);
}

/**
 * 換成桌機版面時關閉 popover；桌機沒有它的樣式。手機橫放時寬度超過分界，同樣算桌機版面。
 * 裡面的影片在全螢幕播放時不關：關閉會讓影片暫停並消失，使用者只是把手機轉橫來看。
 */
export function closeOnDesktop(popover) {
    const update = () => {
        if (state.layout !== "desktop" || hasFullscreenVideo(popover)) return;
        if (popover.matches(":popover-open")) popover.hidePopover();
    };
    const updateLater = () => setTimeout(update, ROTATE_BACK);
    onChange(update);
    popover.addEventListener("fullscreenchange", updateLater);
    popover.addEventListener("webkitendfullscreen", updateLater, true);    // iPhone；不會冒泡
}
