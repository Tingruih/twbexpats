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

const loading = new Map();

function loadOnce(url, create) {
    if (!loading.has(url)) {
        loading.set(url, new Promise((resolve, reject) => {
            const el = create();
            el.addEventListener("load", resolve);
            el.addEventListener("error", () => {
                el.remove();
                loading.delete(url);
                reject(new Error(`無法載入 ${url}`));
            });
            document.head.append(el);
        }));
    }
    return loading.get(url);
}

/** 載入外部套件的 script，同一個網址只載入一次。integrity 為 SRI 雜湊。 */
export function loadScript(src, integrity) {
    return loadOnce(src, () => {
        const script = Object.assign(document.createElement("script"), { src });
        if (integrity) Object.assign(script, { integrity, crossOrigin: "anonymous" });
        return script;
    });
}

export function loadStylesheet(href, integrity) {
    return loadOnce(href, () => {
        const link = Object.assign(document.createElement("link"), { rel: "stylesheet", href });
        if (integrity) Object.assign(link, { integrity, crossOrigin: "anonymous" });
        return link;
    });
}
