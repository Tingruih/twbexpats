/**
 * 依 data-component 啟動零件。名稱對應的模組路徑由 build 產生（data-json="components"），
 * 沒有 JS 的零件不在表中。一個元素可以有多個零件，以空白分隔。
 */
import { readJson } from "./dom.js";

const modules = readJson("components") ?? {};
const mounted = new WeakMap();
let nextId = 0;

function load(name) {
    return import(modules[name]);
}

function namesOf(el) {
    return el.dataset.component.split(" ").filter((name) => name in modules);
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
 * 啟動 container 內的所有零件；同一個元素的同一個零件只啟動一次。
 * 回傳是否全部成功，由呼叫端決定要不要告訴使用者。
 */
export async function mountAll(container) {
    linkControls(container);
    const results = await Promise.all(componentsIn(container).flatMap((el) => {
        const done = mounted.get(el) ?? new Set();
        mounted.set(el, done);
        return namesOf(el).filter((name) => !done.has(name)).map(async (name) => {
            done.add(name);
            try {
                (await load(name)).mount(el);
                return true;
            } catch (error) {
                // 一個零件失敗不影響其他零件
                done.delete(name);
                console.error(`零件 ${name} 啟動失敗`, error);
                return false;
            }
        });
    }));
    return results.every(Boolean);
}

/** 只下載零件的模組，不啟動。模組可另外匯出 preload(root) 預先準備自己需要的東西。 */
export function preload(container) {
    return Promise.all(componentsIn(container).flatMap((el) => namesOf(el).map(async (name) => {
        const module = await load(name);
        await module.preload?.(el);
    })));
}
