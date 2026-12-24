/** 每一頁的入口：啟動零件。 */
import { mountAll } from "./mount.js";

mountAll(document.body);

// iOS Safari 要有觸控監聽，:active 才會生效；按住時的變色都靠它
document.addEventListener("touchstart", () => {}, { passive: true });
