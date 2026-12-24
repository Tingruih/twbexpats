/** 沒有專屬零件的 DOM 工具。 */

/** 轉義後才能放進 innerHTML 或屬性。 */
export function escapeHtml(value) {
    const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
    return String(value ?? "").replace(/[&<>"']/g, (char) => entities[char]);
}

/** 讀取頁面內嵌的 <script type="application/json" data-json="name">；沒有時回傳 null。 */
export function readJson(name, root = document) {
    const script = root.querySelector(`script[data-json="${name}"]`);
    return script ? JSON.parse(script.textContent) : null;
}
