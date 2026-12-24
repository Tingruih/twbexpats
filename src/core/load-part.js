/**
 * 取得區塊內容的唯一入口。內容不是在外框裡的 <template data-layout>，就是另一個檔案。
 * 檔案的網址寫在外框的設定裡（render/parts.py 產生），JS 不自行組路徑：
 *   {years: {"2026": {levels, desktop, mobile} 或 {levels, shared} 或 {levels, data}}}
 */
const cache = new Map();

/** 抓一個檔案，同一個網址只抓一次；失敗時移除快取，下次可以重試。 */
export function fetchOnce(url, parse) {
    if (!cache.has(url)) {
        const request = fetch(url).then((response) => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return parse(response);
        });
        request.catch(() => cache.delete(url));
        cache.set(url, request);
    }
    return cache.get(url);
}

export function fetchJson(url) {
    return fetchOnce(url, (response) => response.json());
}

/** HTML 片段來自本站 build 的輸出，內容已由 Jinja 轉義。 */
function fetchTemplate(url) {
    return fetchOnce(url, async (response) => {
        const template = document.createElement("template");
        template.innerHTML = await response.text();
        return template;
    });
}

/**
 * 回傳 {template} 或 {data}。
 * block 是外框元素，config 是它的設定（沒有逐年內容時為 null）。
 */
export async function loadPart(block, config, { layout, year }) {
    if (!config) return { template: block.querySelector(`template[data-layout="${layout}"]`) };
    const source = config.years[year];
    if (source.data) return { data: await fetchJson(source.data) };
    return { template: await fetchTemplate(source[layout] ?? source.shared) };
}
