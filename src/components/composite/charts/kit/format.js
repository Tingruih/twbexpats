/** 依欄位定義（render/fields/tables.py 的 client_field）格式化數值。 */

/** 沒有 decimals 的欄位原值顯示；percent 欄位的原值是 0 到 1 的小數。 */
export function formatValue({ decimals, percent, unit = "" }, value) {
    if (value == null || value === "") return "-";
    if (decimals == null) return `${value}${unit}`;
    const number = Number(value) * (percent ? 100 : 1);
    return `${number.toFixed(decimals)}${percent ? "%" : unit}`;
}

/** 0 到 1 的小數 → 百分比文字。 */
export function formatPercent(value, decimals = 1) {
    return formatValue({ decimals, percent: true }, value);
}
