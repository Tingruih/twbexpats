/** 球種的名稱與顏色；來源是 site_builder/constants.py 的 PITCH_TYPES。 */
import { readJson } from "../../../../core/dom.js";

const PITCHES = readJson("pitch-types") ?? {};

/** 查不到時回傳 undefined（IN、PO 等不是球種的代碼）。 */
export function pitchInfo(code) {
    return PITCHES[String(code ?? "").toUpperCase()];
}

export function pitchName(code) {
    return pitchInfo(code)?.en ?? String(code ?? "UN");
}

/** 圖表資料已排除非球種代碼，理論上一定查得到；漏掉時用白色，才會被發現。 */
export function pitchColor(code) {
    return pitchInfo(code)?.bg ?? "#ffffff";
}
