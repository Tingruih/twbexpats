/** 每一頁的入口：啟動零件，並在狀態改變後重新安排閒置工作。 */
import { refreshIdle } from "./idle.js";
import { mountAll } from "./mount.js";
import { onChange } from "./state.js";

mountAll(document.body);
onChange(() => refreshIdle());
