/** 球種代碼（FF、SL…）查中英文名稱與顏色；來源是 site_builder/constants.py 的 PITCH_TYPES。 */
import { readJson } from "../dom.js";

const PITCHES = readJson("pitch-types") ?? {};

/** 查不到時回傳 undefined（IN、PO 等不是球種的代碼）。 */
export function pitchInfo(code) {
    return PITCHES[String(code ?? "").toUpperCase()];
}

export function pitchName(code) {
    return pitchInfo(code)?.en ?? String(code ?? "UN");
}

/** 球種底色與文字色的 class（constants.py 產生）。代碼來自資料，只接受簡短的安全字元。 */
export function pitchClass(code) {
    const token = String(code ?? "").toLowerCase();
    return `pitch-${/^[a-z0-9_-]{1,32}$/.test(token) ? token : "unknown"}`;
}

/** 圖表資料已排除非球種代碼，理論上一定查得到；漏掉時用文字的白色，才會被發現。 */
export function pitchColor(code) {
    return pitchInfo(code)?.bg ?? "var(--text-1)";
}
