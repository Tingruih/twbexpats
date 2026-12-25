/** 座標軸：刻度與格線。 */
import { escapeHtml } from "../../../../core/dom.js";

/** min 到 max 的刻度；加上極小值避免浮點誤差漏掉最後一個。 */
export function ticks(min, max, step) {
    const values = [];
    for (let value = min; value <= max + 1e-4; value += step) values.push(value);
    return values;
}

/** 直線（SVG）；kind 對應 axis.css 的 charts__grid--*，空字串是一般格線。 */
export function gridLine(x1, y1, x2, y2, kind = "") {
    const points = [["x1", x1], ["y1", y1], ["x2", x2], ["y2", y2]]
        .map(([name, value]) => `${name}="${Number(value).toFixed(1)}"`);
    return `<line class="charts__grid${kind && ` charts__grid--${kind}`}" ${points.join(" ")}/>`;
}

/** 文字（SVG），內容會轉義；kind 對應 axis.css 的 charts__text--*。 */
export function label(x, y, text, kind) {
    return `<text class="charts__text charts__text--${kind}" x="${Number(x).toFixed(1)}" y="${Number(y).toFixed(1)}">${escapeHtml(text)}</text>`;
}
