/** 翻轉表展開一列後的圖：年度是折線，球種是長條。只產生 SVG 的內容，位置由 stat-matrix.mobile.js 量測。 */

export const PLOT_HEIGHT = 56;
const PLOT_PADDING = 10;            // 上下留給端點的圓圈
export const BAR_HEIGHT = 42;       // 左側說明三行的高度（.stat-matrix__scale 的行高 14px）
const BAR_WIDTH = 22;

/** 折線。points 是 {x, value} 的清單，x 是數字在畫面上的位置（px）。 */
export function lineSvg(points) {
    const values = points.map(({ value }) => value);
    const [min, max] = [Math.min(...values), Math.max(...values)];
    const usable = PLOT_HEIGHT - PLOT_PADDING * 2;
    // 每年都一樣時畫在中間
    const y = (value) => PLOT_PADDING + (max === min ? 0.5 : (max - value) / (max - min)) * usable;
    const path = points.map(({ x, value }, index) => `${index ? "L" : "M"}${x.toFixed(1)} ${y(value).toFixed(1)}`);
    return `<path pathLength="1" d="${path.join("")}"/>`
        + points.map(({ x, value }) => `<circle cx="${x.toFixed(1)}" cy="${y(value).toFixed(1)}" r="3.2"/>`).join("");
}

/** 長條，points 另外帶 color。一律從 0 開始；位移有正有負，負值往下畫。 */
export function barSvg(points) {
    const values = points.map(({ value }) => value);
    const [min, max] = [Math.min(0, ...values), Math.max(0, ...values)];
    const y = (value) => ((max - value) / (max - min || 1)) * BAR_HEIGHT;
    return points.map(({ x, value, color }) => {
        const top = Math.min(y(value), y(0));
        const height = Math.max(1.5, Math.abs(y(value) - y(0)));
        return `<rect x="${(x - BAR_WIDTH / 2).toFixed(1)}" y="${top.toFixed(1)}" width="${BAR_WIDTH}" height="${height.toFixed(1)}" rx="3" fill="${color}" style="--zero: ${y(0).toFixed(1)}px"/>`;
    }).join("");
}
