/**
 * 球種位移散點圖。data 來自 graph/movement.py：
 * points 是定長陣列 [球種, 水平位移, 誘導垂直位移, 球速, 轉速]，pitch_types 是圖例順序。
 */
import { escapeHtml, readJson } from "../../../core/dom.js";
import { formatValue } from "../../../core/format.js";
import { pitchColor, pitchName } from "../../../core/pitch-types.js";
import { gridLine, label, ticks } from "./kit/axis.js";
import { legend } from "./kit/legend.js";
import { attachTooltip } from "./kit/tooltip.js";

// 每個點是單一顆球，欄位名稱與小數位數和逐球紀錄共用
const FIELDS = new Map((readJson("pitch-log-fields") ?? []).map((field) => [field.key, field]));

// 圖會縮放到容器寬度，手機的畫布較窄且接近正方形，文字與點縮放後才看得清楚
const DESKTOP = { WIDTH: 760, HEIGHT: 520, MARGIN: { top: 18, right: 28, bottom: 82, left: 74 } };
const MOBILE = { WIDTH: 420, HEIGHT: 430, MARGIN: { top: 8, right: 8, bottom: 64, left: 56 } };

/** 水平軸左右對稱；兩軸都以 5 吋為單位，且至少涵蓋正負 10 吋。 */
function ranges(points) {
    const xs = points.map(([, hb]) => Math.abs(hb));
    const ys = points.map(([, , ivb]) => ivb);
    const x = Math.max(10, Math.ceil(Math.max(...xs) / 5) * 5);
    const yMin = Math.min(-10, Math.floor(Math.min(...ys) / 5) * 5);
    const yMax = Math.max(10, Math.ceil(Math.max(...ys) / 5) * 5);
    return { x, yMin, yMax };
}

function tooltipHtml([type, hb, ivb, velo, spin]) {
    const rows = [["speed", velo], ["spin", spin], ["hb", hb], ["ivb", ivb]]
        .map(([key, value]) => [FIELDS.get(key), value]);
    return `<div class="charts__tooltip-title">${escapeHtml(pitchName(type))}</div>`
        + rows.map(([field, value]) => (
            `<div class="charts__tooltip-row"><span>${escapeHtml(field.label)}</span><strong>${formatValue(field, value)}</strong></div>`
        )).join("");
}

export function render(el, data, { compact }) {
    const { WIDTH, HEIGHT, MARGIN } = compact ? MOBILE : DESKTOP;
    const PLOT = {
        width: WIDTH - MARGIN.left - MARGIN.right,
        height: HEIGHT - MARGIN.top - MARGIN.bottom,
    };
    const points = data.points.filter(([, hb, ivb]) => hb != null && ivb != null);
    const { x: xMax, yMin, yMax } = ranges(points);
    const toX = (value) => MARGIN.left + ((value + xMax) / (xMax * 2)) * PLOT.width;
    const toY = (value) => MARGIN.top + ((yMax - value) / (yMax - yMin)) * PLOT.height;
    const bottom = HEIGHT - MARGIN.bottom;

    const vertical = ticks(-xMax, xMax, xMax > 20 ? 10 : 5).map((tick) => (
        gridLine(toX(tick), MARGIN.top, toX(tick), bottom, tick === 0 ? "zero" : "")
        + label(toX(tick), bottom + 25, tick, "tick")
    ));
    const horizontal = ticks(yMin, yMax, yMax - yMin > 30 ? 10 : 5).map((tick) => (
        gridLine(MARGIN.left, toY(tick), WIDTH - MARGIN.right, toY(tick), tick === 0 ? "zero-dashed" : "")
        + label(MARGIN.left - 12, toY(tick), tick, "tick-end")
    ));
    const dots = points.map(([type, hb, ivb], index) => (
        `<circle class="charts__point" cx="${toX(hb).toFixed(1)}" cy="${toY(ivb).toFixed(1)}" r="4.6" fill="${pitchColor(type)}" data-index="${index}"/>`
    ));
    const middle = MARGIN.top + PLOT.height / 2;
    const axisX = compact ? 17 : 22;

    el.innerHTML = `<div class="charts__stage"><svg class="charts__svg" viewBox="0 0 ${WIDTH} ${HEIGHT}" role="img" aria-label="Pitch Movement">
        ${vertical.join("")}${horizontal.join("")}${dots.join("")}
        ${label(MARGIN.left + PLOT.width / 2, HEIGHT - (compact ? 10 : 20), "Horizontal Break (in)", "axis")}
        <g transform="rotate(-90 ${axisX} ${middle})">${label(axisX, middle, "Induced Vertical Break (in)", "axis")}</g></svg>
        ${legend(data.pitch_types.map(({ type }) => ({ color: pitchColor(type), text: pitchName(type) })))}</div>`;
    attachTooltip(el.firstElementChild, ".charts__point", ({ dataset }) => tooltipHtml(points[dataset.index]));
    return () => {};
}
