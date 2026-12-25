/**
 * 依 data-component 啟動零件。名稱對應的模組網址由 build 產生（data-json="components"）：
 *   {零件: {all, desktop, mobile}}
 * all 兩種裝置都啟動，另外兩個只在該裝置啟動；沒有 JS 的零件不在表中。
 * 一個元素可以有多個零件，以空白分隔。模組啟動後不會卸載。
 */
import { readJson } from "./dom.js";
import { state } from "./state.js";

const components = readJson("components") ?? {};
const mounted = new WeakMap();      // 元素 -> 已啟動的模組
let nextId = 0;

/**
 * 元素要啟動的模組。裝置看它所在的內容（block.js 標示的 data-layout），不看螢幕：不在目前分頁的
 * 區塊，換裝置後仍留著舊裝置的內容，看螢幕會把手機的模組啟動在桌機的表格上。
 * 還沒掛進頁面的內容沒有標示，以目前的裝置為準。
 */
function modulesOf(el) {
    const layout = el.closest("[data-layout]")?.dataset.layout ?? state.layout;
    return el.dataset.component.split(" ")
        .flatMap((name) => [components[name]?.all, components[name]?.[layout]])
        .filter(Boolean);
}

function componentsIn(container) {
    const found = [...container.querySelectorAll("[data-component]")];
    if (container.matches?.("[data-component]")) found.unshift(container);
    return found;
}

/** aria-controls 需要 id；零件不寫死 id，由這裡產生。 */
function linkControls(container) {
    for (const button of container.querySelectorAll("button[data-controls]")) {
        const target = button.parentElement.querySelector(button.dataset.controls);
        if (!target || button.hasAttribute("aria-controls")) continue;
        target.id ||= `c${++nextId}`;
        button.setAttribute("aria-controls", target.id);
        if (!button.hasAttribute("aria-expanded")) button.setAttribute("aria-expanded", "false");
    }
}

/**
 * 模組下載失敗後的重試。瀏覽器會記住失敗的模組，同一頁再 import 不會重新下載，
 * 只能重新載入頁面；分頁與角色在網址上，載入後仍在同一處。
 */
export function reloadPage() {
    location.reload();
}

/**
 * 啟動 container 內的所有零件；同一個元素的同一支模組只啟動一次。
 * 回傳是否全部成功，由呼叫端決定要不要告訴使用者。
 */
export async function mountAll(container) {
    linkControls(container);
    const results = await Promise.all(componentsIn(container).flatMap((el) => {
        const done = mounted.get(el) ?? new Set();
        mounted.set(el, done);
        return modulesOf(el).filter((url) => !done.has(url)).map(async (url) => {
            done.add(url);
            try {
                const module = await import(url).catch((error) => {
                    // 沒有下載到，下次可以再試。mount 執行到一半才失敗的不重來，監聽會掛兩次
                    done.delete(url);
                    throw error;
                });
                module.mount(el);
                return true;
            } catch (error) {
                // 一個零件失敗不影響其他零件
                console.error(`零件 ${url} 啟動失敗`, error);
                return false;
            }
        });
    }));
    return results.every(Boolean);
}

/** 只下載零件的模組，不啟動。模組可另外匯出 preload(root) 預先準備自己需要的東西。 */
export function preload(container) {
    return Promise.all(componentsIn(container).flatMap((el) => modulesOf(el).map(async (url) => {
        const module = await import(url);
        await module.preload?.(el);
    })));
}
