/**
 * 手機的單場比賽面板：點一場比賽，由底部滑出該場數據與逐球紀錄。
 * root 是比賽清單（stat-rows，sheet=true），每場的 data-src 是逐球資料的網址，空字串代表沒有。
 *
 * 逐球資料有 15 欄，手機放不下，所以分成三層而不是左右滑：
 *   打席    一個打席一組，標題固定在上方
 *   一球    一行，只放序號、球種、結果、球數、球速
 *   展開    進壘位置、位移、轉速等其餘數據，以及影片
 *
 * 低階聯盟的球場大多沒有追蹤設備，整場沒有球種、球速與落點，只列結果與球數。
 */
import { escapeHtml, readJson } from "../../../core/dom.js";
import { formatValue } from "../../../core/format.js";
import { slide } from "../../../core/motion.js";
import { mountAll } from "../../../core/mount.js";
import { fetchJson } from "../../../core/net.js";
import { RESULT_ZH } from "../../../core/pitch-results.js";
import { pitchClass, pitchInfo, pitchName } from "../../../core/pitch-types.js";
import { LOADING_DELAY, createStatus } from "../../../components/basic/status/status.js";
import { playVideo, prepareVideo, videoButton } from "./player.js";

const FIELDS = new Map((readJson("pitch-log-fields") ?? []).map((field) => [field.key, field]));
// 擊球初速與仰角（ev、la）不必展開就看得到
const DETAIL_KEYS = ["ivb", "hb", "spin", "extension"];

const label = (key) => escapeHtml(FIELDS.get(key).label);
const value = (key, pitch) => escapeHtml(formatValue(FIELDS.get(key), pitch[key]));

/** 打席的最後一球帶有 pa_event；比賽中斷時最後一組可能沒有。 */
function plateAppearances(pitches) {
    const groups = [[]];
    for (const pitch of pitches) {
        groups.at(-1).push(pitch);
        if (pitch.pa_event) groups.push([]);
    }
    return groups.filter((group) => group.length);
}

/**
 * 進壘位置（捕手視角）。好球帶、球與距離都用同一個比例，單位是吋：
 *   好球帶  寬 17 吋（本壘板），高度依打者而異
 *   球      直徑 2.9 吋。球心在好球帶外、但球有擦到邊也算好球，所以要畫實際大小才看得出來
 *   外框    偏得太遠的球（全庫約 13%）停在框邊並改成空心，另一個方向仍是實際位置
 */
const PLATE_WIDTH = 17;
const BALL_RADIUS = 1.45;
const FRAME = { width: 44, height: 44 };     // 改寬度時 pitch-sheet.css 的 .pitch-sheet__zone 要一起改
const FRAME_INSET = BALL_RADIUS + 0.8;     // 停在角落的球不可被外框的圓角切到

function zoneSvg({ location, zone, pitch_type: type }) {
    const [x, z, top, bottom] = location.map((feet) => feet * 12);
    const height = top - bottom;
    // 以好球帶中心為原點，向下為正
    const limit = { x: FRAME.width / 2 - FRAME_INSET, y: FRAME.height / 2 - FRAME_INSET };
    const actual = { x, y: (top + bottom) / 2 - z };
    const shown = {
        x: Math.max(-limit.x, Math.min(limit.x, actual.x)),
        y: Math.max(-limit.y, Math.min(limit.y, actual.y)),
    };
    const outside = shown.x !== actual.x || shown.y !== actual.y;
    const [left, up] = [-PLATE_WIDTH / 2, -height / 2];
    const lines = [1, 2].map((n) => (
        `M${left + (n * PLATE_WIDTH) / 3} ${up}v${height}M${left} ${up + (n * height) / 3}h${PLATE_WIDTH}`
    )).join("");
    const name = `${label("zone")} ${value("zone", { zone })}${outside ? "，超出圖框" : ""}`;
    return `<svg class="pitch-sheet__zone" viewBox="${-FRAME.width / 2} ${-FRAME.height / 2} ${FRAME.width} ${FRAME.height}" role="img" aria-label="${name}">`
        + `<path d="${lines}"/><rect x="${left}" y="${up}" width="${PLATE_WIDTH}" height="${height}"/>`
        + `<circle class="${pitchClass(type)}${outside ? " pitch-sheet__ball--outside" : ""}" cx="${shown.x.toFixed(2)}" cy="${shown.y.toFixed(2)}" r="${BALL_RADIUS}"/></svg>`;
}

/** 展開後的內容；沒有東西可看時是空字串，那一球就不能展開。 */
function detailHtml(pitch) {
    const stats = DETAIL_KEYS.filter((key) => pitch[key] != null)
        .map((key) => `<div><dt>${label(key)}</dt><dd>${value(key, pitch)}</dd></div>`);
    const source = [["video", pitch.video], ["play-id", pitch.play_id]].filter(([, content]) => content)
        .map(([name, content]) => `data-${name}="${escapeHtml(content)}"`);
    const video = videoButton(source.join(" "));
    const zone = pitch.location ? zoneSvg(pitch) : "";
    const list = stats.length ? `<dl>${stats.join("")}</dl>` : "";
    return zone || list || video ? `${zone}<div>${list}${video}</div>` : "";
}

function pitchHtml(pitch, order, index, tracked) {
    const { pitch_type: type, pitch_name: name, pre_balls: balls, pre_strikes: strikes } = pitch;
    const canOpen = detailHtml(pitch) !== "";
    const tag = canOpen ? "button" : "div";
    const attributes = canOpen ? ` type="button" aria-expanded="false" data-index="${index}"` : "";
    // 沒有登記的代碼不是球種（故意四壞的 IN 等），改用 API 給的名稱
    const title = pitchInfo(type) ? pitchName(type) : name || type || "-";
    // 打進場內的球最想知道打得多強，不必展開就看得到
    const contact = ["ev", "la"].filter((key) => pitch[key] != null)
        .map((key) => `${label(key)} ${value(key, pitch)}`).join("&ensp;");
    return `<li><${tag} class="pitch-sheet__pitch"${attributes}>`
        + `<i class="${tracked ? pitchClass(type) : ""}">${order}</i>${tracked ? `<b>${escapeHtml(title)}</b>` : ""}`
        + `<span>${escapeHtml(RESULT_ZH[pitch.result] ?? pitch.result ?? "")}${contact ? `<small>${contact}</small>` : ""}</span>`
        + `<span>${balls == null || strikes == null ? "-" : `${escapeHtml(balls)}-${escapeHtml(strikes)}`}</span>`
        + `${tracked ? `<strong>${value("speed", pitch)}</strong>` : ""}</${tag}></li>`;
}

function logHtml(pitches) {
    let index = 0;
    const tracked = pitches.some((pitch) => pitch.pitch_type || pitch.speed != null);
    const columns = (tracked ? ["pitch_type", "result", "balls_strikes", "speed"] : ["result", "balls_strikes"])
        .map((key) => `<span>${label(key)}</span>`);
    const groups = plateAppearances(pitches).map((group) => {
        const { inning, pa_event: event } = group.at(-1);
        const rows = group.map((pitch, order) => pitchHtml(pitch, order + 1, index++, tracked));
        return `<section><h3><span>${escapeHtml(inning ?? "-")} 局</span>${escapeHtml(event || "未完成")}<small>${group.length} 球</small></h3>`
            + `<ol>${rows.join("")}</ol></section>`;
    });
    return `<div class="pitch-sheet__columns" aria-hidden="true"><span></span>${columns.join("")}</div>${groups.join("")}`;
}

function createSheet() {
    const sheet = document.createElement("div");
    sheet.className = "pitch-sheet";
    sheet.dataset.component = "sheet";
    sheet.popover = "auto";
    sheet.setAttribute("role", "dialog");
    sheet.tabIndex = -1;
    sheet.innerHTML = '<header class="pitch-sheet__head" data-sheet-handle><div class="pitch-sheet__title"></div>'
        + '<button type="button" class="pitch-sheet__close">關閉</button></header><div class="pitch-sheet__body"></div>';
    document.body.append(sheet);
    mountAll(sheet);
    return sheet;
}

export function mount(root) {
    let sheet = null;
    let current = null;     // 面板目前顯示的比賽
    let pitches = [];

    async function showLog(item, log) {
        const { src } = item.dataset;
        if (!src) {
            log.replaceChildren(createStatus("這場比賽沒有逐球紀錄"));
            return;
        }
        const isCurrent = () => current === item;
        const timer = setTimeout(() => {
            if (isCurrent()) log.replaceChildren(createStatus("載入逐球資料中"));
        }, LOADING_DELAY);
        try {
            const loaded = await fetchJson(src);
            // 等待期間可能已經改看另一場
            if (!isCurrent()) return;
            pitches = loaded;
            log.innerHTML = logHtml(pitches);
            log.classList.toggle("pitch-sheet__log--basic", !log.querySelector("strong"));
        } catch {
            if (isCurrent()) log.replaceChildren(createStatus("逐球資料載入失敗", { onRetry: () => showLog(item, log) }));
        } finally {
            clearTimeout(timer);
        }
    }

    /** 沒有進全螢幕、留在原地播放的影片，收合或關閉面板後不可繼續出聲。 */
    function pauseVideos(container) {
        container.querySelectorAll("video").forEach((video) => video.pause());
    }

    function togglePitch(button) {
        const open = button.getAttribute("aria-expanded") !== "true";
        let detail = button.nextElementSibling;
        if (!detail) {
            // 外層只給 slide 改變高度：內距在內層，收合時才會真的縮到 0
            detail = document.createElement("div");
            detail.hidden = true;
            detail.innerHTML = `<div class="pitch-sheet__detail">${detailHtml(pitches[button.dataset.index])}</div>`;
            button.after(detail);
            const video = detail.querySelector(".pitch-sheet__video");
            if (video) prepareVideo(video).catch(() => {});     // 點播放時會再查一次
        }
        if (!open) pauseVideos(detail);
        button.setAttribute("aria-expanded", String(open));
        slide(detail, open);
    }

    function onSheetClick({ target }) {
        const pitch = target.closest(".pitch-sheet__pitch");
        const video = target.closest(".pitch-sheet__video");
        if (pitch) togglePitch(pitch);
        else if (video) playVideo(video);
        else if (target.closest(".pitch-sheet__close")) sheet.hidePopover();
    }

    function open(item) {
        if (!sheet) {
            sheet = createSheet();
            sheet.addEventListener("click", onSheetClick);
            sheet.addEventListener("toggle", ({ newState }) => {
                if (newState === "closed") pauseVideos(sheet);
            });
        }
        current = item;
        const lead = item.querySelector(".stat-rows__lead");
        sheet.querySelector(".pitch-sheet__title").replaceChildren(...lead.cloneNode(true).children);
        sheet.setAttribute("aria-label", lead.querySelector("b").textContent.trim());
        const log = document.createElement("div");
        log.className = "pitch-sheet__log";
        const body = sheet.querySelector(".pitch-sheet__body");
        body.replaceChildren(item.querySelector(".stat-rows__grid").cloneNode(true), log);
        sheet.showPopover();
        body.scrollTop = 0;
        sheet.focus({ preventScroll: true });
        showLog(item, log);
    }

    // 按下的瞬間就開始抓，面板滑上來時通常已經到了
    root.addEventListener("pointerdown", ({ target }) => {
        const src = target.closest(".stat-rows__item")?.dataset.src;
        if (src) fetchJson(src).catch(() => {});
    });
    root.addEventListener("click", ({ target }) => {
        const item = target.closest(".stat-rows__row")?.closest(".stat-rows__item");
        if (item) open(item);
    });
}
