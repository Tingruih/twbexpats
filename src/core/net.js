/** 下載工具。同一個網址只下載一次，失敗後可以重試。 */

const requests = new Map();

/** 同一個網址只執行一次 start()，之後共用同一個 Promise；失敗時移除，下次可以重試。 */
function once(url, start) {
    if (!requests.has(url)) {
        const request = start();
        request.catch(() => requests.delete(url));
        requests.set(url, request);
    }
    return requests.get(url);
}

/** 抓一個檔案，parse 把 Response 轉成要用的內容。 */
export function fetchOnce(url, parse) {
    return once(url, async () => {
        const response = await fetch(url);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return parse(response);
    });
}

export function fetchJson(url) {
    return fetchOnce(url, (response) => response.json());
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

/** 載入外部套件的 script。integrity 為 SRI 雜湊。 */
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
