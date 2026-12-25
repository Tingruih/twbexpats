/**
 * 表頭說明：滑鼠移到帶 data-tip 或 data-formula 的元素上時顯示。
 *   data-tip      文字，可換行
 *   data-formula  KaTeX 公式
 *   data-legend   [[英文, 中文], ...] 對照表的 JSON
 *   data-diagram  示意圖名稱，見 DIAGRAMS
 */
import { whenIdle } from "../../../core/idle.js";
import { loadScript, loadStylesheet } from "../../../core/net.js";
import { onChange } from "../../../core/state.js";
import { zoneDiagram } from "./zone-diagram.desktop.js";

const KATEX = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min";
const DIAGRAMS = { zone: zoneDiagram };
const TARGET = "[data-tip], [data-formula]";

let tip = null;
let active = null;

function element(className, content = "") {
    const el = document.createElement("div");
    el.className = className;
    el.textContent = content;
    return el;
}

function legend(raw) {
    const grid = element("tooltip__legend");
    for (const [term, zh] of JSON.parse(raw)) {
        grid.append(element("", term), element("", zh || "-"));
    }
    return grid;
}

function formula(source) {
    const el = element("tooltip__formula", source);
    // 還沒載入完成時先顯示原始公式
    window.katex?.render(source, el, { throwOnError: false, displayMode: false });
    return el;
}

function place(target) {
    const box = target.getBoundingClientRect();
    const left = box.left + box.width / 2 - tip.offsetWidth / 2;
    const above = box.top - tip.offsetHeight - 6;
    tip.style.left = `${Math.max(4, Math.min(left, innerWidth - tip.offsetWidth - 4))}px`;
    tip.style.top = `${above < 4 ? box.bottom + 6 : above}px`;
}

function show(target) {
    if (!tip) {
        tip = element("tooltip");
        document.body.append(tip);
        window.addEventListener("resize", () => active && place(active));
    }
    active = target;
    const { tip: text, formula: source, diagram, legend: rows } = target.dataset;
    tip.replaceChildren(...[
        text && element("tooltip__title", text),
        source && formula(source),
        diagram && DIAGRAMS[diagram](),
        rows && legend(rows),
    ].filter(Boolean));
    tip.hidden = false;
    place(target);
}

function hide() {
    active = null;
    tip.hidden = true;
}

// 說明框掛在 body 上，換成手機版面後沒有它的樣式
onChange(({ layout }) => layout && active && hide());

export function mount(root) {
    root.addEventListener("mouseover", (event) => {
        const target = event.target.closest(TARGET);
        if (target && target !== active) show(target);
    });
    root.addEventListener("mouseout", (event) => {
        if (active && !active.contains(event.relatedTarget)) hide();
    });

    // 有公式才需要 KaTeX
    if (root.querySelector("[data-formula]")) {
        whenIdle()
            .then(() => Promise.all([loadStylesheet(`${KATEX}.css`), loadScript(`${KATEX}.js`)]))
            .then(() => active && show(active))   // 說明框開著時換成排版後的公式
            .catch(() => {});   // 載不到時繼續顯示原始公式
    }
}
