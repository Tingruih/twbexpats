/**
 * 進壘位置（捕手視角）。好球帶、球與距離都用同一個比例，單位是吋：
 *   好球帶  寬 17 吋（本壘板），高度依打者而異
 *   球      直徑 2.9 吋。球心在好球帶外、但球有擦到邊也算好球，所以要畫實際大小才看得出來
 *   外框    偏得太遠的球（全庫約 13%）停在框邊並改成空心，另一個方向仍是實際位置
 */
import { fieldLabel, fieldText } from "../../../core/baseball/pitch-fields.js";
import { pitchClass } from "../../../core/baseball/pitch-types.js";

const PLATE_WIDTH = 17;
const BALL_RADIUS = 1.45;
const FRAME = { width: 44, height: 44 };
const FRAME_INSET = BALL_RADIUS + 0.8;     // 停在角落的球不可被外框的圓角切到
// 外框寬度是九宮格左邊留白的幾倍；pitch-log.mobile.css 用它讓九宮格對齊球種名稱
const SCALE = FRAME.width / ((FRAME.width - PLATE_WIDTH) / 2);

export function zoneSvg({ location, zone, pitch_type: type }) {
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
    const name = `${fieldLabel("zone")} ${fieldText("zone", { zone })}${outside ? "，超出圖框" : ""}`;
    return `<svg class="pitch-log__zone" style="--zone-scale: ${SCALE}" viewBox="${-FRAME.width / 2} ${-FRAME.height / 2} ${FRAME.width} ${FRAME.height}" role="img" aria-label="${name}">`
        + `<path d="${lines}"/><rect x="${left}" y="${up}" width="${PLATE_WIDTH}" height="${height}"/>`
        + `<circle class="${pitchClass(type)}${outside ? " pitch-log__ball--outside" : ""}" cx="${shown.x.toFixed(2)}" cy="${shown.y.toFixed(2)}" r="${BALL_RADIUS}"/></svg>`;
}
