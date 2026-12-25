/** 逐球影片的來源：兩種裝置共用。桌機在視窗播放（.desktop.js），手機直接進全螢幕（.mobile.js）。 */
import { escapeHtml } from "../../../core/dom.js";
import { fetchOnce } from "../../../core/net.js";

const SAVANT = "https://baseballsavant.mlb.com/sporty-videos?playId=";
// 影片頁裡的 mp4 網址
const MP4 = /https:\/\/sporty-clips\.mlb\.com\/[^"'<>\\\s]+?\.mp4/;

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
