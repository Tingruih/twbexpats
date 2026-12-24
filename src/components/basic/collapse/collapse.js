/**
 * 展開收合。一個 root 可以有很多組，每組以 data-collapse-item 包住：
 *   data-collapse-trigger  點了切換
 *   data-collapse-content  被切換的元素，可以有多個（表格的多列）
 * 展開時從該組送出會冒泡的 collapse-open 事件，供延遲載入內容的零件使用。
 */
import { slide } from "../../../core/motion.js";

export function mount(root) {
    root.addEventListener("click", (event) => {
        const trigger = event.target.closest("[data-collapse-trigger]");
        const item = trigger?.closest("[data-collapse-item]");
        if (!item || !root.contains(item)) return;

        const open = item.classList.toggle("collapse--open");
        for (const content of item.querySelectorAll("[data-collapse-content]")) slide(content, open);
        // 表格列不是按鈕，加 aria-expanded 沒有意義
        if (trigger.matches("button")) trigger.setAttribute("aria-expanded", String(open));
        if (open) item.dispatchEvent(new CustomEvent("collapse-open", { bubbles: true }));
    });
}
