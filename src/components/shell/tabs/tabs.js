/** 分頁導覽。面板的顯示由 tabs.j2 產生的樣式依 <html data-tab> 決定，這裡只改狀態。 */
import { reduceMotion } from "../../../core/motion.js";
import { onChange, setTab, state } from "../../../core/state.js";

/** 目前分頁的面板在頁面上的位置。 */
function panelTop() {
    const panel = document.querySelector(`[data-panel="${state.tab}"]`);
    return panel ? panel.getBoundingClientRect().top + window.scrollY : 0;
}

export function mount(root) {
    const buttons = [...root.querySelectorAll("[data-tab]")];

    root.addEventListener("click", (event) => {
        const button = event.target.closest("[data-tab]");
        if (!button) return;
        // 點目前的分頁：回到頂端
        if (button.dataset.tab === state.tab) {
            window.scrollTo({ top: 0, behavior: reduceMotion() ? "auto" : "smooth" });
            return;
        }
        setTab(button.dataset.tab);
        // 前一個分頁捲到一半時，新分頁從開頭看起
        if (window.scrollY > panelTop()) window.scrollTo(0, panelTop());
    });

    onChange(({ tab }) => {
        if (!tab) return;
        for (const button of buttons) {
            if (button.dataset.tab === state.tab) button.setAttribute("aria-current", "page");
            else button.removeAttribute("aria-current");
        }
    });
}
