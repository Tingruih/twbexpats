/**
 * 下拉選單列。選擇改變時送出會冒泡的 filter-change 事件，detail 為 {name}。
 * 外層用 readFilters 取得目前的選擇，用 setOptions 更新連動的選項。
 */
const PICKING = "filter-bar__select--picking";

export function mount(root) {
    root.addEventListener("change", (event) => {
        const name = event.target.dataset.filter;
        event.target.dataset.picked = event.target.value;
        root.dispatchEvent(new CustomEvent("filter-change", { bubbles: true, detail: { name } }));
    });

    // iOS 關閉選單後 :focus 仍殘留，點旁邊取消時也不一定觸發 blur，
    // 所以另外監聽 touchstart 清除標記
    const clear = () => {
        for (const select of root.querySelectorAll(`.${PICKING}`)) select.classList.remove(PICKING);
    };
    root.addEventListener("focusin", (event) => event.target.classList.add(PICKING));
    root.addEventListener("focusout", clear);
    root.addEventListener("change", clear);
    document.addEventListener("touchstart", (event) => {
        if (!event.target.closest?.("select")) clear();
    }, { passive: true });
}

/** 目前的選擇：{名稱: 值}。沒有篩選列時為空物件。 */
export function readFilters(root) {
    const selects = root ? [...root.querySelectorAll("[data-filter]")] : [];
    return Object.fromEntries(selects.map((select) => [select.dataset.filter, select.value]));
}

/**
 * 更新一個選單的選項 [[值, 文字]]。只保留使用者親手選的值（data-picked），否則選第一個：
 * 某年只有 AAA 時會自動選到 AAA，若把它當成使用者的選擇，換回其他年份就會少顯示比賽。
 */
export function setOptions(root, name, options) {
    const select = root.querySelector(`[data-filter="${name}"]`);
    if (!select) return;
    select.replaceChildren(...options.map(([value, text]) => new Option(text, value)));
    const { picked } = select.dataset;
    if (options.some(([value]) => value === picked)) select.value = picked;
    select.disabled = options.length === 0;
}

/**
 * 依層級與左右側決定顯示哪些內容：元素帶 data-level／data-side，與選擇相同才顯示；
 * 層級選 _all（site_builder/levels.py 的 ALL_LEVELS）時全部顯示。
 */
export function applyFilters(container, { level, side }) {
    const toggle = (name, selected) => {
        if (selected === undefined) return;
        for (const el of container.querySelectorAll(`[data-${name}]`)) {
            el.hidden = selected !== "_all" && el.dataset[name] !== selected;
        }
    };
    toggle("level", level);
    toggle("side", side);
}
