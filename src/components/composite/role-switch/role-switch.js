/** 投打切換按鈕。外觀由 <html data-role> 決定，這裡處理點擊與 aria 狀態。 */
import { onChange, setRole, state } from "../../../core/state.js";

export function mount(root) {
    const buttons = [...root.querySelectorAll("[data-set-role]")];
    const sync = () => {
        for (const button of buttons) {
            button.setAttribute("aria-pressed", String(button.dataset.setRole === state.role));
        }
    };

    root.addEventListener("click", (event) => {
        const button = event.target.closest("[data-set-role]");
        if (button) setRole(button.dataset.setRole);
    });
    onChange(sync);
    sync();
}
