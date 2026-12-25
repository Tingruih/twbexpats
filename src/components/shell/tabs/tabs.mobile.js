/** 手機的分頁導覽：往下捲時收起、換分頁後播放圖示的動畫。切換分頁在 tabs.js。 */
import { onChange } from "../../../core/state.js";

// 捲動超過這個距離（px）才收起或顯示，手指輕微晃動不會讓導覽閃動
const SCROLL_SLOP = 6;

export function mount(root) {
    // 開啟頁面時不播，換過分頁才加上。不監聽點擊：tabs.js 先處理，那時已經分不出點的是不是目前的分頁
    onChange(({ tab }) => tab && root.classList.add("tabs--tapped"));

    // 往下捲收起，往上捲或回到頂端時顯示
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
