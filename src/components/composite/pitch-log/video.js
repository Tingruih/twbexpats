/**
 * 逐球影片視窗。資料內有 mp4 網址時直接播放；只有 play_id 時，點了才到
 * Baseball Savant 的影片頁查詢 mp4 網址。
 */
import { fetchOnce } from "../../../core/load-part.js";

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

function close() {
    overlay?.remove();
    overlay = null;
}

async function findMp4(playId) {
    if (!playId) throw new Error("沒有 play_id，無法查詢");
    return fetchOnce(SAVANT + encodeURIComponent(playId), async (response) => {
        const html = await response.text();
        // 網址可能寫在 JSON 字串或屬性裡，先還原轉義的斜線與 &
        const url = MP4.exec(html.replaceAll("\\/", "/").replaceAll("&amp;", "&"))?.[0];
        if (!url) throw new Error("頁面上沒有影片");
        return url;
    });
}

function createVideo(src) {
    return Object.assign(document.createElement("video"), {
        controls: true, autoplay: true, playsInline: true, src,
    });
}

function createMessage(text) {
    const el = document.createElement("div");
    el.className = "pitch-log__message";
    el.textContent = text;
    return el;
}

function open(content) {
    close();
    const button = Object.assign(document.createElement("button"), {
        type: "button", className: "pitch-log__close", textContent: "×",
    });
    button.setAttribute("aria-label", "關閉");
    const player = document.createElement("div");
    player.className = "pitch-log__player";
    player.append(button, content);
    overlay = document.createElement("div");
    overlay.className = "pitch-log__overlay";
    overlay.append(player);
    overlay.addEventListener("click", (event) => {
        if (event.target === overlay || event.target === button) close();
    });
    document.body.append(overlay);
    return overlay;
}

/** 參數是播放按鈕的 dataset：video（mp4 網址）與 playId；video 不能用時以 playId 查詢。 */
export async function openVideo({ video, playId }) {
    if (video && isTrusted(video)) {
        open(createVideo(video));
        return;
    }
    const message = createMessage("載入影片中...");
    const current = open(message);
    try {
        const src = await findMp4(playId);
        // 查詢期間可能已經關閉，或改看另一球
        if (overlay === current) message.replaceWith(createVideo(src));
    } catch {
        message.textContent = "此球目前沒有可播放影片";
    }
}
