/** 桌機的逐球影片視窗。 */
import { onChange } from "../../../core/state.js";
import { findVideo } from "./pitch-video.js";

let overlay = null;

function close() {
    overlay?.remove();
    overlay = null;
}

// 視窗掛在 body 上，換成手機版面後沒有它的樣式，影片也會繼續出聲
onChange(({ layout }) => layout && close());

function createVideo(src) {
    return Object.assign(document.createElement("video"), {
        controls: true, autoplay: true, playsInline: true, src,
    });
}

function createMessage(text) {
    const el = document.createElement("div");
    el.className = "pitch-video__message";
    el.textContent = text;
    return el;
}

function open(content) {
    close();
    const button = Object.assign(document.createElement("button"), {
        type: "button", className: "pitch-video__close", textContent: "×",
    });
    button.setAttribute("aria-label", "關閉");
    const player = document.createElement("div");
    player.className = "pitch-video__player";
    player.append(button, content);
    overlay = document.createElement("div");
    overlay.className = "pitch-video";
    overlay.append(player);
    overlay.addEventListener("click", (event) => {
        if (event.target === overlay || event.target === button) close();
    });
    document.body.append(overlay);
    return overlay;
}

/** 打開視窗並播放，參數同 findVideo。 */
export async function openVideo(source) {
    const message = createMessage("載入影片中...");
    const current = open(message);
    const src = await findVideo(source).catch(() => null);   // 查詢失敗與沒有影片，對使用者都是不能播放
    // 查詢期間可能已經關閉，或改看另一球
    if (overlay !== current) return;
    if (src) message.replaceWith(createVideo(src));
    else message.textContent = "此球目前沒有可播放影片";
}
