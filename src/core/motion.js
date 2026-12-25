/** 展開與收合的高度動畫，以及動畫共用的曲線與「減少動態」設定。 */
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const running = new WeakMap();

/** 起步快、收尾慢：styles/tokens.css 的 --glide。樣式表載入失敗時沒有值，而 animate() 不接受空字串。 */
export function glide() {
    return getComputedStyle(document.documentElement).getPropertyValue("--glide").trim() || "ease";
}

const DURATION = 320;

export function reduceMotion() {
    return reduced.matches;
}

/**
 * 顯示或隱藏 el，高度平順變化；動畫途中再次呼叫會從當下的高度接續。回傳這段動畫，直接切換時沒有。
 * el 本身不可有上下內距，否則高度縮不到 0，開始與結束時會跳一下；內距放在裡面一層。
 * 表格列的高度無法做動畫，直接切換。
 */
export function slide(el, open) {
    const from = el.hidden ? 0 : el.offsetHeight;
    running.get(el)?.cancel();
    el.hidden = !open;
    if (reduceMotion() || el instanceof HTMLTableRowElement) return;

    // 收合時內容要留到動畫結束才隱藏
    el.hidden = false;
    const to = open ? el.offsetHeight : 0;
    const animation = el.animate(
        { height: [`${from}px`, `${to}px`], opacity: open ? [0, 1] : [1, 0] },
        { duration: DURATION, easing: glide() },
    );
    running.set(el, animation);
    el.style.overflow = "clip";
    animation.onfinish = () => {
        el.style.overflow = "";
        el.hidden = !open;
    };
    return animation;
}

/**
 * 執行 change 改變版面，並讓 elements 從舊位置滑到新位置；前後都不在畫面上的不動。
 * 用在位置由 order、外距或 DOM 順序決定的情況，這些無法用 CSS 轉場。
 */
export function moveWith(elements, change, duration) {
    if (reduceMotion()) {
        change();
        return;
    }
    const before = elements.map((el) => el.getBoundingClientRect());
    change();
    const easing = glide();
    const inView = ({ top, bottom }) => bottom > 0 && top < innerHeight;
    elements.forEach((el, index) => {
        const [from, to] = [before[index], el.getBoundingClientRect()];
        const [x, y] = [from.left - to.left, from.top - to.top];
        if ((!x && !y) || !(inView(from) || inView(to))) return;
        el.animate({ transform: [`translate(${x}px, ${y}px)`, "none"] }, { duration, easing });
    });
}
