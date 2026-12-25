/** 手機的搜尋模式：點放大鏡展開輸入框，取消或 Escape 收合並清除關鍵字。篩選在 player-search.js。 */
import { glide, reduceMotion } from "../../../core/motion.js";
import { onChange } from "../../../core/state.js";

const OPEN = "player-search--open";

export function mount(root) {
    const input = root.querySelector("input");
    const trigger = root.querySelector(".player-search__trigger");
    const lead = root.querySelector(".player-search__lead");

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
            trigger.animate({ transform: [move, "none"] }, { duration: 320, easing: glide() });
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
        // 由程式改變內容時瀏覽器不會送出，player-search.js 靠它重新篩選
        input.dispatchEvent(new Event("input"));
    }

    trigger.addEventListener("click", () => {
        setOpen(true);
        input.focus();
    });
    root.querySelector(".player-search__cancel").addEventListener("click", close);
    root.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !root.classList.contains(OPEN)) return;
        event.preventDefault();
        close();
        trigger.focus();
    });

    // 桌機沒有取消鈕，不收合的話左側會一直是 inert。文字與篩選結果留著，桌機的輸入框看得到
    onChange(({ layout }) => layout && root.classList.contains(OPEN) && setOpen(false));
}
