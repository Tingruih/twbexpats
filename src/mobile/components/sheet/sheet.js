/**
 * 底部面板的手勢：跟著手指往下拖，放開時依距離與速度決定關閉或彈回。
 * 開關本身由瀏覽器的 popover 處理，這裡不介入。
 * 面板內容可以捲動時，在標題列加上 data-sheet-handle，只有那裡能拖。
 */
import { onChange, state } from "../../../core/state.js";

const CLOSE_DISTANCE = 0.35;    // 拖超過面板高度的這個比例就關閉
const CLOSE_SPEED = 0.5;        // 或放開時每毫秒超過這麼多 px（快速往下甩）
const TAP_SLOP = 8;             // 移動小於這個距離（px）算點擊，不是拖曳

export function mount(root) {
    let drag = null;

    root.addEventListener("pointerdown", (event) => {
        if (state.layout !== "mobile") return;
        if (root.querySelector("[data-sheet-handle]") && !event.target.closest("[data-sheet-handle]")) return;
        drag = { id: event.pointerId, start: event.clientY, y: 0, speed: 0, last: event };
    });

    root.addEventListener("pointermove", (event) => {
        if (event.pointerId !== drag?.id) return;
        const y = Math.max(0, event.clientY - drag.start);
        if (y > TAP_SLOP) root.setPointerCapture(event.pointerId);
        const elapsed = event.timeStamp - drag.last.timeStamp;
        if (elapsed > 0) drag.speed = (event.clientY - drag.last.clientY) / elapsed;
        drag.y = y;
        drag.last = event;
        root.style.transition = "none";
        root.style.translate = `0 ${y}px`;
    });

    const release = (event) => {
        if (event.pointerId !== drag?.id) return;
        const { y, speed } = drag;
        drag = null;
        // 清掉行內樣式後，由 CSS 的轉場從放開的位置接續
        root.style.transition = "";
        root.style.translate = "";
        const farEnough = y > root.offsetHeight * CLOSE_DISTANCE || (y > TAP_SLOP && speed > CLOSE_SPEED);
        if (event.type === "pointerup" && farEnough) root.hidePopover();
    };
    root.addEventListener("pointerup", release);
    root.addEventListener("pointercancel", release);

    // 點面板上方變暗的部分（sheet.css 的 ::after）
    root.addEventListener("click", (event) => {
        // 以鍵盤按下按鈕時座標是 0，要排除
        if (event.target === root && event.clientY < root.getBoundingClientRect().top) root.hidePopover();
    });

    // 連結預設可以拖曳，會搶走手勢
    root.addEventListener("dragstart", (event) => event.preventDefault());

    // 桌機把面板攤平在頁面上，不能留在開啟狀態
    onChange(({ layout }) => {
        if (layout && root.matches(":popover-open")) root.hidePopover();
    });
}
