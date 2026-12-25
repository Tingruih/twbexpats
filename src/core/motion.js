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
 * 顯示或隱藏 el，高度平順變化；動畫途中再次呼叫會從當下的高度接續。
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
}
