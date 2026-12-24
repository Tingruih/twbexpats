/** 圖表上跟著游標的提示框。 */

/**
 * root 內符合 selector 的元素在游標移入時顯示提示框，content(el) 回傳 HTML，
 * 回傳空值則不顯示。提示框放在 root 裡，root 必須是定位元素。
 */
export function attachTooltip(root, selector, content) {
    const tip = document.createElement("div");
    tip.className = "charts__tooltip";
    tip.hidden = true;
    root.append(tip);

    // 依游標在左右半邊決定放哪一側，才不會蓋住旁邊的點；並限制在 root 之內
    const place = (event) => {
        const box = root.getBoundingClientRect();
        const x = event.clientX - box.left;
        const y = event.clientY - box.top;
        const left = x >= root.clientWidth / 2 ? x - tip.offsetWidth - 18 : x + 18;
        const clamp = (value, max) => Math.max(8, Math.min(value, max - 8));
        tip.style.left = `${clamp(left, root.clientWidth - tip.offsetWidth)}px`;
        tip.style.top = `${clamp(y - tip.offsetHeight / 2, root.clientHeight - tip.offsetHeight)}px`;
    };

    root.addEventListener("pointerover", (event) => {
        const html = event.target.matches(selector) && content(event.target);
        if (!html) return;
        tip.innerHTML = html;
        tip.hidden = false;
        place(event);
    });
    root.addEventListener("pointermove", (event) => {
        if (!tip.hidden) place(event);
    });
    root.addEventListener("pointerout", (event) => {
        if (event.target.matches(selector)) tip.hidden = true;
    });
}
