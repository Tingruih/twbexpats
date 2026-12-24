/** 圖例：一排「色塊＋文字」。shape 為 dot、square、line、dashed。 */
import { escapeHtml } from "../../../../core/dom.js";

export function legend(items, { upper = false } = {}) {
    const html = items.map(({ color, text, shape = "dot" }) => (
        `<span class="charts__legend-item"><i class="charts__swatch charts__swatch--${shape}"`
        + ` style="--color: ${escapeHtml(color)}"></i>${escapeHtml(text)}</span>`
    ));
    return `<div class="charts__legend${upper ? " charts__legend--upper" : ""}">${html.join("")}</div>`;
}
