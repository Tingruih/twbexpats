const loaded = new Promise((resolve) => {
    if (document.readyState === "complete") resolve();
    else window.addEventListener("load", resolve, { once: true });
});

/** 頁面載入完成且瀏覽器閒置時完成；預載前先等它，不跟第一個畫面搶資源。 */
export async function whenIdle() {
    await loaded;
    await new Promise((resolve) => {
        // timeout：一直沒有空檔時最晚也會執行。Safari 不支援 requestIdleCallback
        if (window.requestIdleCallback) requestIdleCallback(resolve, { timeout: 2000 });
        else setTimeout(resolve, 50);
    });
}
