/** 分頁導覽。面板的顯示由 tabs.j2 產生的樣式依 <html data-tab> 決定，這裡只改狀態。 */
import { onChange, setTab, state } from "../../../core/state.js";

export function mount(root) {
    const buttons = [...root.querySelectorAll("[data-tab]")];

    root.addEventListener("click", (event) => {
        const button = event.target.closest("[data-tab]");
        if (button) setTab(button.dataset.tab);
    });

    onChange(({ tab }) => {
        if (!tab) return;
        for (const button of buttons) {
            if (button.dataset.tab === state.tab) button.setAttribute("aria-current", "page");
            else button.removeAttribute("aria-current");
        }
    });

    // 手機：往下捲收起、往上捲或回到頂端時顯示（桌機的樣式不受影響）
    let lastY = window.scrollY;
    let scheduled = false;
    window.addEventListener("scroll", () => {
        if (scheduled) return;
        scheduled = true;
        requestAnimationFrame(() => {
            const y = window.scrollY;
            if (y !== lastY) root.classList.toggle("tabs--hidden", y > 0 && y > lastY);
            lastY = y;
            scheduled = false;
        });
    }, { passive: true });
}
