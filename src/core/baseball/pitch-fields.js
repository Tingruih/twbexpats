/** 逐球紀錄的欄位定義（render/fields/tables.py 的 PITCH_LOG），逐球表格、手機面板與位移圖共用。 */
import { escapeHtml, readJson } from "../dom.js";
import { formatValue } from "../format.js";

export const PITCH_FIELDS = readJson("pitch-log-fields") ?? [];

const byKey = new Map(PITCH_FIELDS.map((field) => [field.key, field]));

/** 欄位名稱，已轉義，可直接放進 HTML。 */
export function fieldLabel(key) {
    return escapeHtml(byKey.get(key).label);
}

/** pitch 在這個欄位的數值文字，已轉義，可直接放進 HTML。 */
export function fieldText(key, pitch) {
    return escapeHtml(formatValue(byKey.get(key), pitch[key]));
}

/** 投這一球之前的好壞球數，例如「2-1」；資料缺漏時是「-」。 */
export function ballCount({ pre_balls: balls, pre_strikes: strikes }) {
    return balls == null || strikes == null ? "-" : `${balls}-${strikes}`;
}
