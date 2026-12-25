/**
 * 賽季走勢圖：每場結束時的累計數據，加上賽季平均虛線。
 * data 是 graph/season_trend.py 的逐場清單，options.field 是選到的數據。
 */
import { formatValue } from "../../../core/format.js";
import { loadScript } from "../../../core/net.js";
import { legend } from "./kit/legend.js";

const CHART_JS = "https://cdn.jsdelivr.net/npm/chart.js@4.5.1/dist/chart.umd.min.js";
const CHART_JS_HASH = "sha384-jb8JQMbMoBUzgWatfe6COACi2ljcDdZQ2OxczGA3bGNeWe+6DChMTBJemed7ZnvJ";

export function loadLibrary() {
    return loadScript(CHART_JS, CHART_JS_HASH);
}

// 手機的圖以固定高度填滿寬度，不照桌機的寬高比縮小
const MOBILE_HEIGHT = 260;

/** canvas 不解析 CSS 變數，畫圖前先讀出實際的顏色。 */
function readColors(el) {
    const style = getComputedStyle(el);
    const read = (name) => style.getPropertyValue(name).trim();
    // 逗號寫法：canvas 對 rgb(r g b / a) 的支援較晚
    const alpha = (name, value) => `rgba(${read(name).split(/\s+/).join(", ")}, ${value})`;
    return {
        line: read("--chart-line"),
        average: read("--chart-average"),
        axis: read("--chart-axis"),
        background: read("--bg"),
        grid: alpha("--primary-rgb", 0.05),
        fade: (value) => alpha("--chart-line-rgb", value),
    };
}

/**
 * 提示框裡的線段樣本。Chart.js 預設把色塊畫成高度 0 的矩形，路徑會來回描一次，
 * 虛線的空隙因此被填滿；自己畫一條線才能保留虛線。
 */
function lineSample({ borderColor, borderDash = [] }) {
    const canvas = Object.assign(document.createElement("canvas"), { width: 22, height: 4 });
    const context = canvas.getContext("2d");
    context.strokeStyle = borderColor;
    context.lineWidth = 2;
    context.setLineDash(borderDash);
    context.beginPath();
    context.moveTo(0, 2);
    context.lineTo(22, 2);
    context.stroke();
    return canvas;
}

function datasets(values, field, colors, gradient, compact) {
    const average = values.at(-1);
    return [
        {
            label: field.label,
            data: values,
            borderColor: colors.line,
            backgroundColor: gradient,
            borderWidth: compact ? 2.25 : 2.5,
            pointBackgroundColor: colors.line,
            pointBorderColor: colors.background,
            pointBorderWidth: 2,
            pointRadius: compact ? 3.5 : 4,
            pointHoverRadius: compact ? 5 : 6,
            fill: true,
            tension: 0.35,
        },
        {
            // 每場的值本身就是累計到該場的數據，所以賽季平均就是最後一場的值
            label: "賽季平均",
            data: values.map(() => average),
            borderColor: colors.average,
            borderWidth: 1.5,
            borderDash: [6, 4],
            // 不畫點，但保留可以觸發提示框的範圍
            pointRadius: 0,
            pointHitRadius: 8,
            fill: false,
            tension: 0,
        },
    ];
}

/** 手機：手指碰到的點顯示提示框。 */
function enableTouch(canvas, chart) {
    canvas.addEventListener("touchstart", (event) => {
        const [touch] = event.touches;
        const points = chart.getElementsAtEventForMode(event, "nearest", { intersect: true }, true);
        if (!points.length) return;
        chart.setActiveElements(points);
        chart.tooltip.setActiveElements(points, { x: touch.clientX, y: touch.clientY });
        chart.update();
    }, { passive: true });
}

export function render(el, data, { compact, field }) {
    const games = data.filter((game) => game[field.key] != null);
    const scale = field.percent ? 100 : 1;
    // 圖上的數值已經乘過 100，格式化時不能再乘一次
    const format = (value) => formatValue({
        decimals: field.decimals, unit: field.percent ? "%" : field.unit,
    }, value);
    const colors = readColors(el);

    const holder = document.createElement("div");
    holder.className = "charts__trend";
    const canvas = document.createElement("canvas");
    if (compact) holder.style.height = `${MOBILE_HEIGHT}px`;
    else canvas.height = 80;    // 與預設寬度 300 的比例決定高度
    holder.append(canvas);

    const context = canvas.getContext("2d");
    const gradient = context.createLinearGradient(0, 0, 0, compact ? MOBILE_HEIGHT : 300);
    gradient.addColorStop(0, colors.fade(compact ? 0.32 : 0.35));
    gradient.addColorStop(1, colors.fade(0));
    const lines = datasets(games.map((game) => game[field.key] * scale), field, colors, gradient, compact);

    el.innerHTML = legend(lines.map(({ label, borderColor, borderDash }) => ({
        color: borderColor, text: label, shape: borderDash ? "dashed" : "line",
    })));
    el.append(holder);

    const chart = new window.Chart(context, {
        type: "line",
        data: { labels: games.map((game) => game.date), datasets: lines },
        options: {
            responsive: true,
            maintainAspectRatio: !compact,
            // 只在碰到某條線的點時顯示，而且只顯示那條線自己的數值
            interaction: { mode: "nearest", intersect: true },
            plugins: {
                // 圖例用 HTML 畫（kit/legend.js），字級與間距才好控制
                legend: { display: false },
                tooltip: {
                    usePointStyle: true,
                    boxWidth: 22,
                    boxHeight: 0,
                    callbacks: {
                        label: ({ dataset, parsed, datasetIndex, dataIndex }) => {
                            // 跨層級時標出這場的層級；平均線不對應單場比賽
                            const level = datasetIndex === 0 && games[dataIndex].level_label;
                            return `${dataset.label}: ${format(parsed.y)}${level ? `  [${level}]` : ""}`;
                        },
                        labelPointStyle: ({ dataset }) => ({ pointStyle: lineSample(dataset), rotation: 0 }),
                    },
                },
            },
            scales: {
                x: {
                    grid: { color: colors.grid },
                    // 手機放不下所有日期：只留幾個、保持水平，不要斜著擠在一起
                    ticks: { color: colors.axis, ...(compact && { maxRotation: 0, maxTicksLimit: 6 }) },
                },
                y: { grid: { color: colors.grid }, ticks: { color: colors.axis, callback: (value) => format(Number(value)) } },
            },
        },
    });
    if (compact) enableTouch(canvas, chart);
    return () => chart.destroy();
}
