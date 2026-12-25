/**
 * 手機翻轉表：
 *   左右滑     表頭跟著內容移動；左上角提示還有幾欄沒看到，點了捲過去
 *   點一列     收合前一列、展開說明，並在每個數字正下方畫出走勢（年度）或長條（球種，說明在長條左側）
 *   點年度     同年多筆時展開各隊或各層級的欄
 */
import { reduceMotion, slide } from "../../../core/motion.js";

const SUB = "stat-matrix__sub";
const PLOT_HEIGHT = 56;
const PLOT_PADDING = 10;
const BAR_WIDTH = 22;
const BAR_HEIGHT = 42;      // 左側說明三行的高度（.stat-matrix__scale 的行高 14px）；長條沒有端點的圓圈，不必留白
const EXPAND_MS = 340;     // 欄寬動畫的時間（stat-matrix.mobile.css 的 width），多留一格

/** 「24.6%」→ 24.6；「-」、空白、「5-3」不是單一數值，回傳 null。 */
function toNumber(text) {
    const value = text.trim().replace("%", "");
    return value === "" || Number.isNaN(Number(value)) ? null : Number(value);
}

/** 文字本身的水平中心；儲存格靠右對齊，不能用格子的中心。 */
function textCenter(el) {
    const range = document.createRange();
    range.selectNodeContents(el);
    const { left, width } = range.getBoundingClientRect();
    return left + width / 2;
}

function lineSvg(points) {
    const values = points.map(({ value }) => value);
    const [min, max] = [Math.min(...values), Math.max(...values)];
    const usable = PLOT_HEIGHT - PLOT_PADDING * 2;
    // 每年都一樣時畫在中間
    const y = (value) => PLOT_PADDING + (max === min ? 0.5 : (max - value) / (max - min)) * usable;
    const path = points.map(({ x, value }, index) => `${index ? "L" : "M"}${x.toFixed(1)} ${y(value).toFixed(1)}`);
    return `<path pathLength="1" d="${path.join("")}"/>`
        + points.map(({ x, value }) => `<circle cx="${x.toFixed(1)}" cy="${y(value).toFixed(1)}" r="3.2"/>`).join("");
}

/** 長條一律從 0 開始；位移有正有負，負值往下畫。 */
function barSvg(points) {
    const values = points.map(({ value }) => value);
    const [min, max] = [Math.min(0, ...values), Math.max(0, ...values)];
    const y = (value) => ((max - value) / (max - min || 1)) * BAR_HEIGHT;
    return points.map(({ x, value, color }) => {
        const top = Math.min(y(value), y(0));
        const height = Math.max(1.5, Math.abs(y(value) - y(0)));
        return `<rect x="${(x - BAR_WIDTH / 2).toFixed(1)}" y="${top.toFixed(1)}" width="${BAR_WIDTH}" height="${height.toFixed(1)}" rx="3" fill="${color}" style="--zero: ${y(0).toFixed(1)}px"/>`;
    }).join("");
}

export function mount(root) {
    const head = root.querySelector(".stat-matrix__head");
    const body = root.querySelector(".stat-matrix__body");
    const corner = head.querySelector(".stat-matrix__label");
    const [title, more] = corner.children;
    const isTimeline = root.classList.contains("stat-matrix--timeline");
    const heads = [...corner.parentElement.children].slice(1).filter((el) => !el.classList.contains(SUB));

    // ── 左右滑 ──

    const valueArea = () => ({
        left: corner.getBoundingClientRect().right,
        right: root.getBoundingClientRect().right,
    });

    /** 沒看到的欄數：年度藏在左邊，球種藏在右邊。 */
    function hiddenCount() {
        const { left, right } = valueArea();
        return heads.filter((el) => {
            const box = el.getBoundingClientRect();
            return isTimeline ? box.left < left - 2 : box.right > right + 2;
        }).length;
    }

    /** 標籤後面有沒有被蓋住的欄；年度由右向左捲，最左邊是捲動的終點。 */
    function isCut() {
        const start = isTimeline ? body.clientWidth - body.scrollWidth : 0;
        return body.scrollLeft > start + 1;
    }

    function updateMore() {
        const scrollable = body.scrollWidth > body.clientWidth + 1;
        root.classList.toggle("stat-matrix--cut", isCut());
        title.hidden = scrollable;
        more.hidden = !scrollable;
        if (!scrollable) return;
        const count = hiddenCount();
        if (isTimeline) more.textContent = count ? `‹ 另 ${count} 年` : "回最新 ›";
        else more.textContent = count ? `另 ${count} 種 ›` : "‹ 回開頭";
    }

    let scheduled = false;
    body.addEventListener("scroll", () => {
        head.scrollLeft = body.scrollLeft;
        if (scheduled) return;
        scheduled = true;
        requestAnimationFrame(() => {
            scheduled = false;
            updateMore();
        });
    }, { passive: true });

    more.addEventListener("click", () => {
        const { left, right } = valueArea();
        const page = (right - left) * (isTimeline ? -1 : 1);
        const behavior = reduceMotion() ? "auto" : "smooth";
        // 兩種方向的起點都是 0
        if (hiddenCount()) body.scrollBy({ left: page, behavior });
        else body.scrollTo({ left: 0, behavior });
    });

    // ── 點一列 ──

    /** 球種：說明放在長條左側；三行放不下時左側只留名稱，補充說明接在長條下方。 */
    function placeNote(row, chart) {
        const text = row.dataset.note ?? "";
        const note = chart.nextElementSibling;
        const beside = document.createElement("span");
        chart.firstElementChild.replaceChildren(beside);
        let rest = text;
        if (!chart.hidden) {
            beside.textContent = text;
            // 第一次展開時還是隱藏的，量不到高度
            const detail = chart.parentElement;
            const { hidden } = detail;
            detail.hidden = false;
            const fits = beside.offsetHeight <= BAR_HEIGHT;
            detail.hidden = hidden;
            // 名稱到第一個換行或括號為止；都沒有時整段放在下方
            const end = fits ? text.length : Math.max(0, text.search(/\n|（/));
            beside.textContent = text.slice(0, end);
            rest = text.slice(end).trim();
        }
        note.textContent = rest;
        note.hidden = !rest;
    }

    function draw(row, { still = false } = {}) {
        const chart = row.nextElementSibling.querySelector(".stat-matrix__chart");
        const [scale, svg] = chart.children;
        const { left } = row.getBoundingClientRect();
        const cells = [...row.querySelectorAll(`[role="cell"]:not(.${SUB})`)];
        const points = cells.map((cell, index) => ({
            text: cell.textContent,
            value: toNumber(cell.textContent),
            x: textCenter(cell) - left,
            tag: heads[index].querySelector(".tag"),
        })).filter(({ value }) => value !== null);
        // 只有一個數值時沒有東西可以比較
        chart.hidden = points.length < 2;
        if (!isTimeline) placeNote(row, chart);
        if (chart.hidden) return;
        svg.setAttribute("width", row.offsetWidth);
        svg.classList.toggle("stat-matrix__plot--still", still);
        if (isTimeline) {
            const sorted = [...points].sort((a, b) => b.value - a.value);
            scale.replaceChildren(...[sorted[0], sorted.at(-1)].map(({ text }) => {
                const el = document.createElement("span");
                el.textContent = text;
                return el;
            }));
        }
        svg.innerHTML = isTimeline ? lineSvg(points) : barSvg(points.map((point) => ({
            ...point, color: getComputedStyle(point.tag).color,
        })));
    }

    function createDetail(row) {
        const detail = document.createElement("div");
        detail.className = "stat-matrix__detail";
        detail.hidden = true;
        detail.innerHTML = `<div class="stat-matrix__chart"><div class="stat-matrix__scale"${isTimeline ? ' aria-hidden="true"' : ""}></div>`
            + `<svg class="stat-matrix__plot" aria-hidden="true" height="${isTimeline ? PLOT_HEIGHT : BAR_HEIGHT}"></svg></div><p class="stat-matrix__note"></p>`;
        // 球種的說明每次畫圖時由 placeNote 分配位置
        if (isTimeline) detail.lastElementChild.textContent = row.dataset.note ?? "";
        row.after(detail);
        return detail;
    }

    /** 展開中的列；一張表同時只展開一列，焦點才清楚，頁面也不會越來越長。 */
    const openButton = () => body.querySelector('.stat-matrix__label [aria-expanded="true"]');

    /** 收合前一列。它在上方時內容會往上移，所以跟著捲動，讓剛點的 row 停在手指的位置。 */
    function collapsePrevious(row) {
        const button = openButton();
        if (!button) return;
        const detail = button.closest(".stat-matrix__row").nextElementSibling;
        const { top } = row.getBoundingClientRect();
        button.setAttribute("aria-expanded", "false");
        slide(detail, false);

        // 使用者開始下一個動作就停止，不和手指搶捲動
        let released = false;
        window.addEventListener("pointerdown", () => { released = true; }, { once: true });
        (function hold() {
            if (released) return;
            window.scrollBy({ top: row.getBoundingClientRect().top - top, behavior: "instant" });
            if (!detail.hidden) requestAnimationFrame(hold);
        })();
    }

    body.addEventListener("click", (event) => {
        const row = event.target.closest(".stat-matrix__row");
        const button = row?.querySelector(".stat-matrix__label button");
        if (!button) return;
        const next = row.nextElementSibling;
        const detail = next?.matches(".stat-matrix__detail") ? next : createDetail(row);
        const open = button.getAttribute("aria-expanded") !== "true";
        if (open) collapsePrevious(row);
        button.setAttribute("aria-expanded", String(open));
        if (open) draw(row);
        slide(detail, open);
    });

    function redraw() {
        const row = openButton()?.closest(".stat-matrix__row");
        if (row) draw(row, { still: true });
    }

    // ── 點年度 ──

    let target = null;      // 最近一次展開的第一欄，或收合的年度
    let expandUntil = 0;

    /** 欄寬改變後重新對齊：剛展開的欄停在標籤右邊、表頭與內容捲到同一處、走勢點對準數字。 */
    function realign() {
        const gap = target ? target.getBoundingClientRect().left - valueArea().left : 0;
        if (gap < 0) body.scrollLeft += gap;
        // 表頭可能比內容晚一步變寬，那時同步的捲動位置會被截短，所以每次都重設
        head.scrollLeft = body.scrollLeft;
        redraw();
    }

    /** 欄寬變化的期間每一格都對齊，不會展開在看不到的地方。 */
    function follow() {
        realign();
        if (performance.now() < expandUntil) {
            requestAnimationFrame(follow);
            return;
        }
        target = null;
        updateMore();
    }

    // 實際變完的時間可能比預期晚（裝置忙碌、減少動態效果），變完時再對齊一次
    let settling = false;
    root.addEventListener("transitionend", ({ propertyName }) => {
        if (propertyName !== "width" || settling) return;
        settling = true;
        requestAnimationFrame(() => {
            settling = false;
            realign();
            updateMore();
        });
    });

    head.addEventListener("click", (event) => {
        const button = event.target.closest(".stat-matrix__expand");
        if (!button) return;
        const open = button.getAttribute("aria-expanded") !== "true";
        button.setAttribute("aria-expanded", String(open));
        const subs = [...root.querySelectorAll(`.${SUB}[data-group="${button.dataset.group}"]`)];
        for (const el of subs) el.classList.toggle(`${SUB}--open`, open);
        root.style.setProperty("--columns", heads.length + head.querySelectorAll(`.${SUB}--open`).length);
        target = open ? subs[0] : button;
        expandUntil = performance.now() + (reduceMotion() ? 0 : EXPAND_MS);
        requestAnimationFrame(follow);
    });

    // 轉向、或所在的層級由隱藏變成顯示時，寬度才會有正確的值。
    // 展開一列只改變高度，不可重畫：會中斷正在播放的走勢動畫
    let width = 0;
    new ResizeObserver(([{ contentRect }]) => {
        if (contentRect.width === width) return;
        width = contentRect.width;
        realign();
        updateMore();
    }).observe(body);
}
