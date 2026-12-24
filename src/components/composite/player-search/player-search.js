/** 姓名搜尋。輸入時送出會冒泡的 player-search 事件，由列表篩選卡片。 */
import { GLIDE, reduceMotion } from "../../../core/motion.js";

const OPEN = "player-search--open";

export function mount(root) {
    const input = root.querySelector("input");
    const trigger = root.querySelector(".player-search__trigger");
    const cancel = root.querySelector(".player-search__cancel");
    const lead = root.querySelector(".player-search__lead");

    function search() {
        const query = input.value;
        root.classList.toggle("player-search--filtering", query.trim() !== "");
        root.dispatchEvent(new CustomEvent("player-search", { bubbles: true, detail: { query } }));
    }

    /**
     * 放大鏡的位置由 order 與 margin 決定，這兩個屬性無法平順過渡。
     * 所以先讓版面直接到位，再以 transform 從舊位置動到新位置。
     */
    function setOpen(open) {
        const before = trigger.getBoundingClientRect();
        root.classList.toggle(OPEN, open);
        const after = trigger.getBoundingClientRect();
        if (!reduceMotion()) {
            const move = `translate(${before.left - after.left}px, ${before.top - after.top}px)`;
            trigger.animate({ transform: [move, "none"] }, { duration: 320, easing: GLIDE });
        }
        trigger.setAttribute("aria-expanded", String(open));
        // 收合只是視覺上看不見，還要移出 Tab 順序
        trigger.tabIndex = open ? -1 : 0;
        lead.inert = open;
    }

    function close() {
        setOpen(false);
        if (!input.value) return;
        input.value = "";
        search();
    }

    input.addEventListener("input", search);
    // 舊版 Safari 按清除鈕時只送出 search 事件
    input.addEventListener("search", search);
    // 按「搜尋」時收起螢幕鍵盤，才看得到完整的結果。中文輸入法用 Enter 確認選字，那一下不算：
    // 一般瀏覽器看 isComposing；Safari 在選字結束後才送出 keydown，只能用 keyCode 229 分辨
    input.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.isComposing && event.keyCode !== 229) input.blur();
    });
    trigger.addEventListener("click", () => {
        setOpen(true);
        input.focus();
    });
    cancel.addEventListener("click", close);
    root.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !root.classList.contains(OPEN)) return;
        event.preventDefault();
        close();
        trigger.focus();
    });

    // 瀏覽器回到上一頁時會還原輸入的文字
    if (input.value) search();
}
