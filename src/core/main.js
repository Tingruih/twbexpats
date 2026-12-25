/** 每一頁的入口：啟動零件。 */
import { mountAll } from "./mount.js";
import { onChange } from "./state.js";

mountAll(document.body);
// 換裝置後，補上另一種裝置才需要的模組
onChange(({ layout }) => layout && mountAll(document.body));

// iOS Safari 要有觸控監聽，:active 才會生效；按住時的變色都靠它
document.addEventListener("touchstart", () => {}, { passive: true });
