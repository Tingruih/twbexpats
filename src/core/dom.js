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

const requests = new Map();

/** 同一個網址只執行一次 start()，之後共用同一個 Promise；失敗時移除，下次可以重試。 */
export function once(url, start) {
    if (!requests.has(url)) {
        const request = start();
        request.catch(() => requests.delete(url));
        requests.set(url, request);
    }
    return requests.get(url);
}

function loadElement(url, create) {
    return once(url, () => new Promise((resolve, reject) => {
        const el = create();
        el.addEventListener("load", resolve);
        el.addEventListener("error", () => {
            el.remove();
            reject(new Error(`無法載入 ${url}`));
        });
        document.head.append(el);
    }));
}

/** 載入外部套件的 script，同一個網址只載入一次。integrity 為 SRI 雜湊。 */
export function loadScript(src, integrity) {
    return loadElement(src, () => {
        const script = Object.assign(document.createElement("script"), { src });
        if (integrity) Object.assign(script, { integrity, crossOrigin: "anonymous" });
        return script;
    });
}

export function loadStylesheet(href, integrity) {
    return loadElement(href, () => {
        const link = Object.assign(document.createElement("link"), { rel: "stylesheet", href });
        if (integrity) Object.assign(link, { integrity, crossOrigin: "anonymous" });
        return link;
    });
}
