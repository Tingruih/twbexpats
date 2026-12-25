/**
 * 底部面板的手勢：跟著手指往下拖，放開時依距離與速度決定關閉或彈回。
 * 開關本身由瀏覽器的 popover 處理，這裡不介入。
 * 面板內容可以捲動時，在標題列加上 data-sheet-handle，只有那裡能拖。
 */
import { closeOnDesktop } from "../../../core/popover.mobile.js";
import { state } from "../../../core/state.js";

const CLOSE_DISTANCE = 0.35;    // 拖超過面板高度的這個比例就關閉
const CLOSE_SPEED = 0.5;        // 或放開時每毫秒超過這麼多 px（快速往下甩）
const TAP_SLOP = 8;             // 移動小於這個距離（px）算點擊，不是拖曳
const PAUSE = 100;              // 停住超過這個時間（毫秒）才放開，不算往下甩

export function mount(root) {
    let drag = null;

    root.addEventListener("pointerdown", (event) => {
        if (state.layout !== "mobile") return;
        // 看位置而不看點到哪個元素：把手（::before）與面板上方變暗的部分（::after）都屬於 root，
        // 前者要能拖，後者不行
        const handle = root.querySelector("[data-sheet-handle]") ?? root;
        if (event.clientY < root.getBoundingClientRect().top) return;
        if (event.clientY > handle.getBoundingClientRect().bottom) return;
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
        const { y, last } = drag;
        // 手指停住時不會有 pointermove，speed 仍是停住前的速度
        const speed = event.timeStamp - last.timeStamp > PAUSE ? 0 : drag.speed;
        drag = null;
        // 清掉行內樣式後，由 CSS 的轉場從放開的位置接續
        root.style.transition = "";
        root.style.translate = "";
        const farEnough = y > root.offsetHeight * CLOSE_DISTANCE || (y > TAP_SLOP && speed > CLOSE_SPEED);
        if (event.type === "pointerup" && farEnough) root.hidePopover();
    };
    root.addEventListener("pointerup", release);
    root.addEventListener("pointercancel", release);

    // 點面板上方變暗的部分（sheet.mobile.css 的 ::after）
    root.addEventListener("click", (event) => {
        // 以鍵盤按下按鈕時座標是 0，要排除
        if (event.target === root && event.clientY < root.getBoundingClientRect().top) root.hidePopover();
    });

    // 連結預設可以拖曳，會搶走手勢
    root.addEventListener("dragstart", (event) => event.preventDefault());

    closeOnDesktop(root);
}
