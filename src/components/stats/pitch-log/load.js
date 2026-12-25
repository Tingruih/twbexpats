/** 載入一場的逐球資料。桌機的表格與手機的面板共用，差別只在怎麼畫、怎麼避免重複載入。 */
import { fetchJson } from "../../../core/net.js";
import { LOADING_DELAY, createStatus } from "../../ui/status/status.js";

/** 按下的瞬間先下載；失敗不處理，真正要顯示時會再抓一次。 */
export function prefetch(src) {
    fetchJson(src).catch(() => {});
}

/**
 * 抓一場的逐球資料，交給 draw(pitches) 畫進 el。下載或畫圖失敗時在 el 顯示重試按鈕，按下時呼叫 onRetry。
 * isCurrent() 為 false 代表使用者已經改看別場，不再更新畫面。回傳是否畫成功。
 */
export async function showPitches(el, src, draw, { onRetry, compact = false, isCurrent = () => true }) {
    // 已預先下載完成時這個計時器會先被取消，不會閃過載入中
    const timer = setTimeout(() => {
        if (isCurrent()) el.replaceChildren(createStatus("載入逐球資料中", { compact }));
    }, LOADING_DELAY);
    try {
        const pitches = await fetchJson(src);
        if (!isCurrent()) return false;
        draw(pitches);
        return true;
    } catch {
        if (isCurrent()) el.replaceChildren(createStatus("逐球資料載入失敗", { compact, onRetry }));
        return false;
    } finally {
        clearTimeout(timer);
    }
}
