/**
 * 列表頁：排序與姓名篩選。root 包住控制列與卡片清單；搜尋框以 player-search 事件
 * 送來關鍵字（detail 為 {query}）。
 */
import { glide, reduceMotion } from "../../../core/motion.js";

const ORDER = {
    level: (a, b) => a.dataset.order - b.dataset.order,
    recent: (a, b) => b.dataset.lastGame.localeCompare(a.dataset.lastGame),
};

/** 忽略大小寫、空白與各式連字號，讓「po jung」「pojung」都找得到 Po-Jung。 */
const normalize = (text) => text.toLowerCase().replace(/[\s'’.\-·・‐-―]+/g, "");

/** 執行 change 改變順序，並讓畫面上的卡片從舊位置滑到新位置。 */
function reorder(cards, change) {
    if (reduceMotion()) {
        change();
        return;
    }
    const before = new Map(cards.map((card) => [card, card.getBoundingClientRect()]));
    change();
    const inView = ({ top, bottom }) => bottom > 0 && top < innerHeight;
    for (const card of cards) {
        const [from, to] = [before.get(card), card.getBoundingClientRect()];
        const [x, y] = [from.left - to.left, from.top - to.top];
        // 前後都不在畫面上的不必動
        if ((!x && !y) || !(inView(from) || inView(to))) continue;
        card.animate({ transform: [`translate(${x}px, ${y}px)`, "none"] }, { duration: 420, easing: glide() });
    }
}

export function mount(root) {
    const grid = root.querySelector(".player-card__grid");
    const cards = [...grid.querySelectorAll(".player-card")];
    const names = new Map(cards.map((card) => [card, normalize(card.dataset.name)]));
    const empty = root.querySelector("[data-search-empty]");

    root.addEventListener("click", (event) => {
        const button = event.target.closest("[data-sort]");
        if (!button) return;
        reorder(cards, () => grid.append(...cards.sort(ORDER[button.dataset.sort])));
        for (const other of root.querySelectorAll("[data-sort]")) {
            other.setAttribute("aria-pressed", String(other === button));
        }
    });

    root.addEventListener("player-search", ({ detail }) => {
        const query = normalize(detail.query);
        for (const card of cards) card.hidden = !names.get(card).includes(query);
        empty.hidden = !cards.length || cards.some((card) => !card.hidden);
        empty.textContent = `找不到符合「${detail.query.trim()}」的球員。`;
    });
}
