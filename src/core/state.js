/**
 * 分頁、角色、裝置的唯一來源，並負責寫入網址。
 * 目前的值放在 <html data-tab data-role data-layout>（初值由 boot.js 設定），
 * CSS 與 JS 讀同一份。其他模組不自行判斷螢幕寬度，也不自行讀寫網址。
 */
const { dataset } = document.documentElement;
const listeners = new Set();

export const state = {
    get tab() { return dataset.tab; },
    get role() { return dataset.role; },
    /** "desktop" 或 "mobile" */
    get layout() { return dataset.layout; },
};

function update(name, value) {
    if (dataset[name] === value) return;
    dataset[name] = value;
    for (const listener of [...listeners]) listener({ [name]: true });
}

function writeUrl(name, value) {
    const url = new URL(location.href);
    if (value) url.searchParams.set(name, value);
    else url.searchParams.delete(name);
    history.replaceState(null, "", url);
}

export function setTab(tab) {
    writeUrl("tab", tab);
    update("tab", tab);
}

export function setRole(role) {
    // 主要角色是預設值，不寫進網址
    const [primary] = dataset.roles.split(" ");
    writeUrl("role", role === primary ? null : role);
    update("role", role);
}

/** 狀態改變時呼叫 listener，參數標出改變的項目，例如 {tab: true}。 */
export function onChange(listener) {
    listeners.add(listener);
}

/** 元素屬於目前的角色（沒有標示角色的內容兩個角色共用）。 */
export function inRole(el) {
    const role = el.closest("body [data-role]")?.dataset.role;
    return !role || role === state.role;
}

/** 元素在目前的分頁與角色中，也就是使用者看得到。 */
export function isActive(el) {
    const panel = el.closest("[data-panel]")?.dataset.panel;
    return (!panel || panel === state.tab) && inRole(el);
}

matchMedia("(max-width: 768px)").addEventListener("change", (event) => {
    update("layout", event.matches ? "mobile" : "desktop");
});
