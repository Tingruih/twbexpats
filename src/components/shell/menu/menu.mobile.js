/** 選單的開關由瀏覽器的 popover 處理，這裡只負責換成桌機版面時關閉。 */
import { closeOnDesktop } from "../../../core/popover.mobile.js";

export function mount(root) {
    closeOnDesktop(root);
}
