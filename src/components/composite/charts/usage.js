/** 對左右打的球種使用率：以中線為準的左右橫條圖。data 是 {L: [{type, count, pct}], R: [...]}。 */
import { escapeHtml } from "../../../core/dom.js";
import { gridLine, label, ticks } from "./kit/axis.js";
import { formatPercent } from "./kit/format.js";
import { pitchColor, pitchName } from "./kit/pitches.js";

const WIDTH = 760;
const MIN_HEIGHT = 516;
const MARGIN = { top: 18, right: 54, bottom: 78, left: 116 };
const ROW_HEIGHT = 52;

const total = (rows) => rows.reduce((sum, row) => sum + row.count, 0);

export function render(el, { L: left, R: right }) {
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

    const grid = ticks(-1, 1, 0.25).map((tick) => {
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
    const rows = types.map((type, index) => {
        const y = MARGIN.top + index * rowStep + rowStep / 2;
        return label(MARGIN.left - 18, y, escapeHtml(pitchName(type)), "row")
            + bar(leftRows.get(type), y, -1) + bar(rightRows.get(type), y, 1);
    });

    el.innerHTML = `<svg class="charts__svg" viewBox="0 0 ${WIDTH} ${height}" role="img" aria-label="Pitch Usage by Batter Hand">
        ${grid.join("")}${rows.join("")}
        ${label(center, height - 16, "Usage %", "axis")}
        ${label(center - half / 2, height - 16, `vs LHH (${total(left)})`, "hand")}
        ${label(center + half / 2, height - 16, `vs RHH (${total(right)})`, "hand")}
        ${gridLine(center, MARGIN.top, center, axisEnd, "front")}</svg>`;
    return () => {};
}
