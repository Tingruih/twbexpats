/**
 * 逐球數分布圖：每個球數一個節點，大小為到達比例、外環為球種比例；
 * 連線粗細為轉換次數。資料來自 graph/plinko.py。
 */
import { escapeHtml } from "../../../core/dom.js";
import { formatPercent } from "../../../core/format.js";
import { pitchColor, pitchName } from "../../../core/baseball/pitch-types.js";
import { legend } from "./kit/legend.js";
import { attachTooltip } from "./kit/tooltip.js";

const NODES = ["0-0", "0-1", "1-0", "0-2", "1-1", "2-0", "1-2", "2-1", "3-0", "2-2", "3-1", "3-2"];
const EDGES = [
    ["0-0", "0-1"], ["0-0", "1-0"], ["0-1", "0-2"], ["0-1", "1-1"], ["1-0", "1-1"], ["1-0", "2-0"],
    ["0-2", "1-2"], ["1-1", "1-2"], ["1-1", "2-1"], ["2-0", "2-1"], ["2-0", "3-0"], ["1-2", "2-2"],
    ["2-1", "2-2"], ["2-1", "3-1"], ["3-0", "3-1"], ["2-2", "3-2"], ["3-1", "3-2"],
];
const STEP = 64;

const parse = (count) => count.split("-").map(Number);

/** 每多一球往下一格；壞球往右、好球往左。 */
function position(count) {
    const [balls, strikes] = parse(count);
    return { x: 180 + (balls - strikes) * STEP, y: 72 + (balls + strikes) * STEP };
}

const byCount = (types) => [...types].sort((a, b) => b.count - a.count);

function edgeSvg([from, to], split, splitIndex, maxPitches) {
    const start = position(from);
    const end = position(to);
    const pitches = split.edges.find((edge) => edge.from === from && edge.to === to)?.pitches ?? 0;
    const ratio = pitches / maxPitches;
    // 開根號壓縮差距，次數少的路徑仍看得見
    const width = pitches ? 1.8 + ratio ** 0.62 * 10.4 : 1.15;
    const opacity = pitches ? 0.34 + ratio ** 0.55 * 0.54 : 0.18;
    const line = `x1="${start.x}" y1="${start.y}" x2="${end.x}" y2="${end.y}"`;
    return `<line class="charts__edge" ${line} stroke-width="${width.toFixed(2)}" opacity="${opacity.toFixed(3)}"/>`
        + `<line class="charts__edge-hit" ${line} stroke-width="${Math.max(16, width + 12).toFixed(2)}" data-split="${splitIndex}" data-from="${from}" data-to="${to}"/>`;
}

function nodeSvg(count, split, splitIndex) {
    const { x, y } = position(count);
    const node = split.nodes.find((item) => item.count === count);
    const reached = node?.pitches > 0;
    const radius = reached ? Math.max(15, Math.min(35, 12 + Math.sqrt(node.pct) * 46)) : 12;
    const ring = reached ? Math.max(7, Math.min(11, radius * 0.34)) : 2;
    const length = 2 * Math.PI * radius;
    const circle = (r, attrs) => `<circle cx="${x}" cy="${y}" r="${r.toFixed(2)}" ${attrs}/>`;

    let offset = 0;
    const segments = reached ? byCount(node.pitch_types).map(({ type, pct }) => {
        const dash = pct * length;
        const segment = circle(radius, `fill="none" stroke="${pitchColor(type)}" stroke-width="${ring.toFixed(2)}" stroke-dasharray="${dash.toFixed(2)} ${(length - dash).toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 ${x} ${y})"`);
        offset += dash;
        return segment;
    }) : [];

    return `<text class="charts__count${reached ? "" : " charts__count--empty"}" x="${x}" y="${(y - radius - 10).toFixed(1)}">${count}</text>`
        + circle(radius, `class="charts__ring${reached ? "" : " charts__ring--empty"}" stroke-width="${ring.toFixed(2)}"`)
        + segments.join("")
        + circle(Math.max(3, radius - ring / 2), 'class="charts__node"')
        + (reached ? `<text class="charts__share" x="${x}" y="${y}">${formatPercent(node.pct, 0)}</text>` : "")
        + circle(radius + 9, `class="charts__node-hit" data-split="${splitIndex}" data-count="${count}"`);
}

function nodeTooltip(node) {
    if (!node?.pitches) return "";
    const rows = byCount(node.pitch_types).map(({ type, count, pct }) => (
        `<div class="charts__tooltip-pitch"><i class="charts__swatch charts__swatch--dot" style="--color: ${pitchColor(type)}"></i>`
        + `<span>${escapeHtml(pitchName(type))}</span><strong>${count}</strong><span>${formatPercent(pct)}</span></div>`
    ));
    return `<div class="charts__tooltip-head"><strong>${node.count} Count</strong> <span>${node.pitches} pitches</span></div>${rows.join("")}`;
}

function edgeTooltip(edge) {
    if (!edge?.pitches) return "";
    const isStrike = parse(edge.to)[1] > parse(edge.from)[1];
    return `<div class="charts__tooltip-head charts__tooltip-head--stacked"><strong>${edge.from} → ${edge.to}</strong>`
        + `<span class="charts__outcome charts__outcome--${isStrike ? "strike" : "ball"}">${isStrike ? "Strike" : "Ball"}</span>`
        + `<span>${edge.pitches} pitches</span></div>`;
}

export function render(el, data) {
    const maxPitches = Math.max(1, ...data.splits.flatMap(({ edges }) => edges.map((edge) => edge.pitches)));
    const splits = data.splits.map((split, index) => (
        `<section class="charts__split"><h4>${escapeHtml(split.label)} <span>(${split.pitches} pitches, ${formatPercent(split.pct)})</span></h4>`
        + `<svg class="charts__svg" viewBox="0 0 424 452" role="img" aria-label="${escapeHtml(split.label)}">`
        + EDGES.map((edge) => edgeSvg(edge, split, index, maxPitches)).join("")
        + NODES.map((count) => nodeSvg(count, split, index)).join("")
        + "</svg></section>"
    ));
    const types = data.pitch_types.map(({ type, count, pct }) => ({
        color: pitchColor(type),
        text: `${pitchName(type)} (${count}, ${formatPercent(pct)})`,
        shape: "square",
    }));
    el.innerHTML = `<div class="charts__stage"><div class="charts__splits">${splits.join("")}</div>${legend(types, { upper: true })}</div>`;

    attachTooltip(el.firstElementChild, "[data-split]", ({ dataset }) => {
        const split = data.splits[dataset.split];
        if (dataset.count) return nodeTooltip(split.nodes.find((node) => node.count === dataset.count));
        return edgeTooltip(split.edges.find((edge) => edge.from === dataset.from && edge.to === dataset.to));
    });
    return () => {};
}
