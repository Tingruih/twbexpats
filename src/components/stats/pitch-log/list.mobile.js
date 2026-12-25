/**
 * 逐球 JSON（render/pitch_log.py）→ 手機的清單 HTML。
 *
 * 逐球資料有 15 欄，手機放不下，所以分成三層而不是左右滑：
 *   打席    一個打席一組，標題固定在上方
 *   一球    一行，只放序號、球種、結果、球數、球速
 *   展開    進壘位置、位移、轉速等其餘數據，以及影片
 */
import { escapeHtml } from "../../../core/dom.js";
import { ballCount, fieldLabel, fieldText } from "../../../core/baseball/pitch-fields.js";
import { RESULT_ZH } from "../../../core/baseball/pitch-results.js";
import { pitchClass, pitchInfo, pitchName } from "../../../core/baseball/pitch-types.js";
import { videoAttributes } from "../pitch-video/pitch-video.js";
import { videoButton } from "../pitch-video/pitch-video.mobile.js";
import { zoneSvg } from "./zone.mobile.js";

// 擊球初速與仰角（ev、la）不必展開就看得到
const DETAIL_KEYS = ["ivb", "hb", "spin", "extension"];

/** 低階聯盟的球場大多沒有追蹤設備，整場都沒有球種與球速。 */
export const hasTracking = (pitches) => pitches.some((pitch) => pitch.pitch_type || pitch.speed != null);

/** 打席的最後一球帶有 pa_event；比賽中斷時最後一組可能沒有。 */
function plateAppearances(pitches) {
    const groups = [[]];
    for (const pitch of pitches) {
        groups.at(-1).push(pitch);
        if (pitch.pa_event) groups.push([]);
    }
    return groups.filter((group) => group.length);
}

/** 展開後的內容；沒有東西可看時是空字串，那一球就不能展開。 */
export function detailHtml(pitch) {
    const stats = DETAIL_KEYS.filter((key) => pitch[key] != null)
        .map((key) => `<div><dt>${fieldLabel(key)}</dt><dd>${fieldText(key, pitch)}</dd></div>`);
    const video = videoButton(videoAttributes(pitch));
    const zone = pitch.location ? zoneSvg(pitch) : "";
    const list = stats.length ? `<dl>${stats.join("")}</dl>` : "";
    return zone || list || video ? `${zone}<div>${list}${video}</div>` : "";
}

function pitchHtml(pitch, order, index, tracked) {
    const { pitch_type: type, pitch_name: name } = pitch;
    const canOpen = detailHtml(pitch) !== "";
    const tag = canOpen ? "button" : "div";
    const attributes = canOpen ? ` type="button" aria-expanded="false" data-index="${index}"` : "";
    // 沒有登記的代碼不是球種（故意四壞的 IN 等），改用 API 給的名稱
    const title = pitchInfo(type) ? pitchName(type) : name || type || "-";
    // 打進場內的球最想知道打得多強，不必展開就看得到
    const contact = ["ev", "la"].filter((key) => pitch[key] != null)
        .map((key) => `${fieldLabel(key)} ${fieldText(key, pitch)}`).join("&ensp;");
    return `<li><${tag} class="pitch-log__pitch"${attributes}>`
        + `<i class="${tracked ? pitchClass(type) : ""}">${order}</i>${tracked ? `<b>${escapeHtml(title)}</b>` : ""}`
        + `<span>${escapeHtml(RESULT_ZH[pitch.result] ?? pitch.result ?? "")}${contact ? `<small>${contact}</small>` : ""}</span>`
        + `<span>${escapeHtml(ballCount(pitch))}</span>`
        + `${tracked ? `<strong>${fieldText("speed", pitch)}</strong>` : ""}</${tag}></li>`;
}

/** 整場的清單。tracked 為 false 時只列結果與球數。 */
export function logHtml(pitches, tracked) {
    let index = 0;
    const columns = (tracked ? ["pitch_type", "result", "balls_strikes", "speed"] : ["result", "balls_strikes"])
        .map((key) => `<span>${fieldLabel(key)}</span>`);
    const groups = plateAppearances(pitches).map((group) => {
        const { inning, pa_event: event } = group.at(-1);
        const rows = group.map((pitch, order) => pitchHtml(pitch, order + 1, index++, tracked));
        return `<section><h3><span>${escapeHtml(inning ?? "-")} 局</span>${escapeHtml(event || "未完成")}<small>${group.length} 球</small></h3>`
            + `<ol>${rows.join("")}</ol></section>`;
    });
    return `<div class="pitch-log__columns" aria-hidden="true"><span></span>${columns.join("")}</div>${groups.join("")}`;
}
