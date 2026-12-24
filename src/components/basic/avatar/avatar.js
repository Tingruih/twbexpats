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
    // 圖片可能在這支模組載入之前就已經失敗，那時的 error 事件收不到
    if (img.complete && img.naturalWidth === 0) handleError();
}
