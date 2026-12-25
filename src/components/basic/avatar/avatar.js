/** 頭像載入失敗時先試備用網址，再失敗就顯示文字。 */
export function mount(root) {
    const img = root.querySelector("img");
    const initial = root.querySelector(".avatar__initial");

    function handleError() {
        const fallback = img.dataset.fallback;
        if (fallback) {
            delete img.dataset.fallback;
            img.src = fallback;
            return;
        }
        img.hidden = true;
        initial.hidden = false;
    }

    img.addEventListener("error", handleError);
    // 這支模組載入前的 error 事件收不到，改看樣板 onerror 記下的 data-failed（見 avatar.j2）。
    // 不能用 img.complete && naturalWidth === 0 判斷：lazy 圖片還沒開始下載時，
    // 有些瀏覽器也回報 complete，畫面外的頭像會全部被誤當成失敗而換成備用網址
    if (img.dataset.failed) {
        delete img.dataset.failed;
        handleError();
    }
}
