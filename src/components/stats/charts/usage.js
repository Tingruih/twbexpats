/** 對左右打的球種使用率：以中線為準的左右橫條圖。data 是 {L: [{type, count, pct}], R: [...]}。 */
import { formatPercent } from "../../../core/format.js";
import { pitchColor, pitchName } from "../../../core/baseball/pitch-types.js";
import { gridLine, label, ticks } from "./kit/axis.js";

// 圖會縮放到容器寬度，手機的畫布較窄，文字縮放後才讀得清楚
const DESKTOP = { WIDTH: 760, MIN_HEIGHT: 516, ROW_HEIGHT: 52, MARGIN: { top: 18, right: 54, bottom: 78, left: 116 } };
const MOBILE = { WIDTH: 420, MIN_HEIGHT: 0, ROW_HEIGHT: 46, MARGIN: { top: 4, right: 30, bottom: 72, left: 108 } };

const total = (rows) => rows.reduce((sum, row) => sum + row.count, 0);

export function render(el, { L: left, R: right }, { compact }) {
    const { WIDTH, MIN_HEIGHT, MARGIN, ROW_HEIGHT } = compact ? MOBILE : DESKTOP;
    const byType = (rows) => new Map(rows.map((row) => [row.type, row]));
    const [leftRows, rightRows] = [byType(left), byType(right)];
    const count = (type) => (leftRows.get(type)?.count ?? 0) + (rightRows.get(type)?.count ?? 0);
    const types = [...new Set([...leftRows.keys(), ...rightRows.keys()])]
        .sort((a, b) => count(b) - count(a));

    const height = Math.max(MIN_HEIGHT, MARGIN.top + MARGIN.bottom + types.length * ROW_HEIGHT);
    const half = (WIDTH - MARGIN.left - MARGIN.right) / 2;
    const center = MARGIN.left + half;
    const rowStep = (height - MARGIN.top - MARGIN.bottom) / types.length;
    const barHeight = Math.min(34, Math.max(24, rowStep - 18));
    const axisEnd = height - MARGIN.bottom + 12;

    const grid = ticks(-1, 1, compact ? 0.5 : 0.25).map((tick) => {
        const x = center + tick * half;
        return (tick ? gridLine(x, MARGIN.top, x, axisEnd) : "")
            + label(x, height - 42, `${Math.round(Math.abs(tick) * 100)}%`, "tick");
    });

    // side：-1 往左、1 往右；標籤貼著橫條末端
    const bar = (row, y, side) => {
        if (!row) return "";
        const width = row.pct * half;
        const x = side < 0 ? center - width : center;
        const end = center + side * (width + 9);
        const text = label(Math.max(10, Math.min(WIDTH - 10, end)), y, formatPercent(row.pct), side < 0 ? "value-end" : "value");
        const rect = width
            ? `<rect class="charts__bar" x="${x.toFixed(1)}" y="${(y - barHeight / 2).toFixed(1)}" width="${width.toFixed(1)}" height="${barHeight}" fill="${pitchColor(row.type)}"/>`
            : "";
        return rect + text;
    };
    // 手機左側只放得下一個單字（Knuckle Curve），有空格的名稱排成兩行
    const rowLabel = (name, y) => {
        const lines = compact ? name.split(" ") : [name];
        return lines.map((line, index) => (
            label(MARGIN.left - (compact ? 14 : 18), y + (index - (lines.length - 1) / 2) * 17, line, "row")
        )).join("");
    };
    const rows = types.map((type, index) => {
        const y = MARGIN.top + index * rowStep + rowStep / 2;
        return rowLabel(pitchName(type), y)
            + bar(leftRows.get(type), y, -1) + bar(rightRows.get(type), y, 1);
    });

    el.innerHTML = `<svg class="charts__svg" viewBox="0 0 ${WIDTH} ${height}" role="img" aria-label="Pitch Usage by Batter Hand">
        ${grid.join("")}${rows.join("")}
        ${compact ? "" : label(center, height - 16, "Usage %", "axis")}
        ${label(center - half / 2, height - 16, `vs LHH (${total(left)})`, "hand")}
        ${label(center + half / 2, height - 16, `vs RHH (${total(right)})`, "hand")}
        ${gridLine(center, MARGIN.top, center, axisEnd, "front")}</svg>`;
    return () => {};
}
