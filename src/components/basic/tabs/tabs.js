/** 分頁導覽。面板的顯示由 tabs.j2 產生的樣式依 <html data-tab> 決定，這裡只改狀態。 */
import { reduceMotion } from "../../../core/motion.js";
import { onChange, setTab, state } from "../../../core/state.js";

// 捲動超過這個距離（px）才收起或顯示，手指輕微晃動不會讓導覽閃動
const SCROLL_SLOP = 6;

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
        // icon 的動畫只在使用者點過之後播放
        root.classList.add("tabs--tapped");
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

    // 手機：往下捲收起、往上捲或回到頂端時顯示（桌機的樣式不受影響）
    let lastY = window.scrollY;
    let scheduled = false;
    window.addEventListener("scroll", () => {
        if (scheduled) return;
        scheduled = true;
        requestAnimationFrame(() => {
            scheduled = false;
            const y = Math.max(0, window.scrollY);
            if (y > 0 && Math.abs(y - lastY) < SCROLL_SLOP) return;
            root.classList.toggle("tabs--hidden", y > lastY);
            lastY = y;
        });
    }, { passive: true });
}
