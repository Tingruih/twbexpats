/** 好球帶區域圖：中央九宮格 1 至 9，外圈四象限 11 至 14（捕手視角）。 */
const CELL = { width: 32, height: 36 };
const INNER = { x: 42, y: 46, width: CELL.width * 3, height: CELL.height * 3 };
const OUTER = { x: 6, y: 6, width: 168, height: 188 };

export function zoneDiagram() {
    const midX = INNER.x + INNER.width / 2;
    const midY = INNER.y + INNER.height / 2;
    const right = OUTER.x + OUTER.width;
    const bottom = OUTER.y + OUTER.height;

    // 四象限的分隔線避開中央九宮格
    const dividers = `M${midX} ${OUTER.y}V${INNER.y}M${midX} ${INNER.y + INNER.height}V${bottom}`
        + `M${OUTER.x} ${midY}H${INNER.x}M${INNER.x + INNER.width} ${midY}H${right}`;
    const cells = Array.from({ length: 9 }, (_, index) => {
        const x = INNER.x + (index % 3) * CELL.width;
        const y = INNER.y + Math.floor(index / 3) * CELL.height;
        return `<rect class="tooltip__zone-inner" x="${x}" y="${y}" width="${CELL.width}" height="${CELL.height}"/>`
            + `<text x="${x + CELL.width / 2}" y="${y + CELL.height / 2}">${index + 1}</text>`;
    });
    const corners = [
        [11, OUTER.x + 22, OUTER.y + 24], [12, right - 22, OUTER.y + 24],
        [13, OUTER.x + 22, bottom - 24], [14, right - 22, bottom - 24],
    ].map(([zone, x, y]) => `<text class="tooltip__zone-label" x="${x}" y="${y}">${zone}</text>`);

    const el = document.createElement("div");
    el.className = "tooltip__diagram";
    el.innerHTML = `<svg viewBox="0 0 180 200" width="144" height="160" role="img"
        aria-label="好球帶區域編號圖：中央九宮格 1 至 9，外圈四象限 11 至 14">
        <rect class="tooltip__zone-outer" x="${OUTER.x}" y="${OUTER.y}" width="${OUTER.width}" height="${OUTER.height}" rx="3"/>
        <path class="tooltip__zone-outer" d="${dividers}"/>${cells.join("")}${corners.join("")}</svg>
        <div class="tooltip__caption">1–9 好球帶內 · 11–14 好球帶外（捕手視角）</div>`;
    return el;
}
