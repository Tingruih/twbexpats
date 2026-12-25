/**
 * 列表頁：排序與姓名篩選。root 包住控制列與卡片清單；搜尋框以 player-search 事件
 * 送來關鍵字（detail 為 {query}）。
 */
import { moveWith } from "../../../core/motion.js";

const ORDER = {
    level: (a, b) => a.dataset.order - b.dataset.order,
    recent: (a, b) => b.dataset.lastGame.localeCompare(a.dataset.lastGame),
};

/** 忽略大小寫、空白與各式連字號，讓「po jung」「pojung」都找得到 Po-Jung。 */
const normalize = (text) => text.toLowerCase().replace(/[\s'’.\-·・‐-―]+/g, "");

export function mount(root) {
    const grid = root.querySelector(".player-card__grid");
    const cards = [...grid.querySelectorAll(".player-card")];
    const names = new Map(cards.map((card) => [card, normalize(card.dataset.name)]));
    const empty = root.querySelector("[data-search-empty]");

    root.addEventListener("click", (event) => {
        const button = event.target.closest("[data-sort]");
        if (!button) return;
        // 排序會改變 cards 自己的順序，所以另外複製一份給動畫對照前後位置
        moveWith([...cards], () => grid.append(...cards.sort(ORDER[button.dataset.sort])), 420);
        for (const other of root.querySelectorAll("[data-sort]")) {
            other.setAttribute("aria-pressed", String(other === button));
        }
    });

    function filter(text) {
        const query = normalize(text);
        for (const card of cards) card.hidden = !names.get(card).includes(query);
        empty.hidden = !cards.length || cards.some((card) => !card.hidden);
        empty.textContent = `找不到符合「${text.trim()}」的球員。`;
    }

    root.addEventListener("player-search", ({ detail }) => filter(detail.query));
    // 載入完成前就輸入時，搜尋框可能先啟動，那次的事件沒有收到
    const typed = root.querySelector('[type="search"]').value;
    if (typed) filter(typed);
}
