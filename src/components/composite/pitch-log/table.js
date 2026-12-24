/**
 * 逐球 JSON（render/pitch_log.py）→ 表格 HTML。
 * 欄位的名稱、說明、格式來自 render/fields/tables.py 的 PITCH_LOG。
 */
import { escapeHtml, readJson } from "../../../core/dom.js";
import { formatValue } from "../../../core/format.js";
import { pitchInfo } from "../../../core/pitch-types.js";
import { RESULT_ZH } from "./results.js";

const FIELDS = readJson("pitch-log-fields") ?? [];

/** 該場出現過的值與中文，依次數由多到少（次數相同時依出現順序）。 */
function legendOf(pitches, toPair) {
    const counts = new Map();
    const pairs = new Map();
    for (const pitch of pitches) {
        const pair = toPair(pitch);
        if (!pair) continue;
        counts.set(pair[0], (counts.get(pair[0]) ?? 0) + 1);
        pairs.set(pair[0], pair);
    }
    return [...pairs.values()].sort((a, b) => counts.get(b[0]) - counts.get(a[0]));
}

const LEGENDS = {
    // 沒有中文名的代碼不是球種（IN、PO 等），不列
    pitch_type: ({ pitch_type: type, pitch_name: name }) => {
        const zh = pitchInfo(type)?.zh;
        return zh && [name || type, zh];
    },
    result: ({ result }) => result && [result, RESULT_ZH[result] ?? ""],
};

const DIAGRAMS = { zone: "zone" };

function header(field, pitches) {
    const attrs = [`data-tip="${escapeHtml(field.tip)}"`];
    if (!field.numeric) attrs.push('class="pitch-log__text"');
    if (DIAGRAMS[field.key]) attrs.push(`data-diagram="${DIAGRAMS[field.key]}"`);
    const legend = LEGENDS[field.key] ? legendOf(pitches, LEGENDS[field.key]) : [];
    if (legend.length) attrs.push(`data-legend="${escapeHtml(JSON.stringify(legend))}"`);
    return `<th ${attrs.join(" ")}>${escapeHtml(field.label)}</th>`;
}

/** pitch_type 會成為 class 名稱，只接受簡短的安全字元。 */
function pitchClass(type) {
    const token = String(type ?? "").toLowerCase();
    return /^[a-z0-9_-]{1,32}$/.test(token) ? token : "unknown";
}

function playButton({ video, play_id: playId }) {
    if (!video && !playId) return "-";
    const source = [["video", video], ["play-id", playId]].filter(([, value]) => value)
        .map(([name, value]) => `data-${name}="${escapeHtml(value)}"`);
    return `<button type="button" class="pitch-log__play" ${source.join(" ")} title="播放逐球影片">▶</button>`;
}

/** 不是單純取值的欄位；其餘依欄位定義格式化。 */
const CELLS = {
    number: (pitch, index) => index + 1,
    balls_strikes: ({ pre_balls: balls, pre_strikes: strikes }) => (
        balls == null || strikes == null ? "-" : `${escapeHtml(balls)}-${escapeHtml(strikes)}`
    ),
    pitch_type: ({ pitch_type: type, pitch_name: name }) => (
        `<span class="tag tag--pitch pitch-${pitchClass(type)}">${escapeHtml(name || type || "-")}</span>`
    ),
    pa_event: ({ pa_event: event }) => (
        event ? `<span class="tag tag--event">${escapeHtml(event)}</span>` : ""
    ),
    video: playButton,
};

export function buildTable(pitches) {
    // 影片只有 MLB 的比賽才有，沒有任何影片時不顯示這一欄
    const hasVideo = pitches.some((pitch) => pitch.video || pitch.play_id);
    const fields = FIELDS.filter((field) => field.key !== "video" || hasVideo);
    const rows = pitches.map((pitch, index) => {
        const cells = fields.map((field) => {
            const content = CELLS[field.key]?.(pitch, index)
                ?? escapeHtml(formatValue(field, pitch[field.key]));
            return `<td${field.numeric ? "" : ' class="pitch-log__text"'}>${content}</td>`;
        });
        return `<tr${pitch.pa_event ? ' class="pitch-log__last"' : ""}>${cells.join("")}</tr>`;
    });
    const heads = fields.map((field) => header(field, pitches));
    return `<table data-component="tooltip"><thead><tr>${heads.join("")}</tr></thead>`
        + `<tbody>${rows.join("")}</tbody></table>`;
}
