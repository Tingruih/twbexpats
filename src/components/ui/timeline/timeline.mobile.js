/** 手機的「顯示更多」：展開後不再收合。 */
import { glide, reduceMotion } from "../../../core/motion.js";

export function mount(root) {
    root.querySelector("button")?.addEventListener("click", (event) => {
        const list = root.querySelector(".timeline__list");
        const from = list.offsetHeight;
        root.classList.add("timeline--expanded");
        event.currentTarget.remove();
        if (reduceMotion()) return;
        list.animate(
            { height: [`${from}px`, `${list.offsetHeight}px`], overflow: ["clip", "clip"] },
            { duration: 420, easing: glide() },
        );
    });
}
