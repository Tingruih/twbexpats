/**
 * 逐球影片：查詢影片網址（桌機與手機共用），以及桌機的影片視窗。
 * 手機直接進全螢幕，見 pitch-video.mobile.js。
 */
import { escapeHtml } from "../../../core/dom.js";
import { fetchOnce } from "../../../core/net.js";
import { onChange } from "../../../core/state.js";

const SAVANT = "https://baseballsavant.mlb.com/sporty-videos?playId=";
// 影片頁裡的 mp4 網址
const MP4 = /https:\/\/sporty-clips\.mlb\.com\/[^"'<>\\\s]+?\.mp4/;

let overlay = null;

/** 只播放 MLB 網域的影片（/content 端點給的網址分散在好幾個 mlb.com 子網域）。 */
function isTrusted(url) {
    try {
        const { protocol, hostname } = new URL(url);
        return protocol === "https:" && hostname.endsWith(".mlb.com");
    } catch {
        return false;   // 不是完整網址
    }
}

/**
 * 播放按鈕的 data-* 屬性，findVideo 由按鈕的 dataset 讀回。pitch 是逐球資料的一球；
 * 沒有影片來源時是空字串。
 */
export function videoAttributes({ video, play_id: playId }) {
    return [["video", video], ["play-id", playId]].filter(([, value]) => value)
        .map(([name, value]) => `data-${name}="${escapeHtml(value)}"`).join(" ");
}

function close() {
    overlay?.remove();
    overlay = null;
}

// 視窗掛在 body 上，換成手機版面後沒有它的樣式，影片也會繼續出聲
onChange(({ layout }) => layout && close());

/**
 * 影片網址，沒有影片時是 null，查詢失敗時丟出錯誤。參數是播放按鈕的 dataset（videoAttributes）：
 * 資料內有 mp4 網址（video）時直接用，否則以 playId 到 Baseball Savant 的影片頁查詢。
 */
export async function findVideo({ video, playId }) {
    if (video && isTrusted(video)) return video;
    if (!playId) return null;
    return fetchOnce(SAVANT + encodeURIComponent(playId), async (response) => {
        const html = await response.text();
        // 網址可能寫在 JSON 字串或屬性裡，先還原轉義的斜線與 &
        return MP4.exec(html.replaceAll("\\/", "/").replaceAll("&amp;", "&"))?.[0] ?? null;
    });
}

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

/** 桌機的影片視窗，參數同 findVideo。 */
export async function openVideo(source) {
    const message = createMessage("載入影片中...");
    const current = open(message);
    const src = await findVideo(source).catch(() => null);   // 查詢失敗與沒有影片，對使用者都是不能播放
    // 查詢期間可能已經關閉，或改看另一球
    if (overlay !== current) return;
    if (src) message.replaceWith(createVideo(src));
    else message.textContent = "此球目前沒有可播放影片";
}
