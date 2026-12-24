// 一般連線下小檔案會在這之前完成，超過這個時間（毫秒）才顯示載入中
export const LOADING_DELAY = 300;

/**
 * 載入中與載入失敗的訊息；外觀與 status.j2 的空狀態相同。
 * options.compact 用在表格列等小範圍；options.onRetry 有值時附上重試按鈕。
 */
export function createStatus(text, { compact = false, onRetry } = {}) {
    const el = document.createElement("div");
    el.className = compact ? "status status--compact" : "status";
    el.setAttribute("role", "status");
    el.append(text);
    if (onRetry) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "button";
        button.textContent = "重試";
        button.addEventListener("click", onRetry);
        el.append(button);
    }
    return el;
}
