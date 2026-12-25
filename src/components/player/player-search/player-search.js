/** 姓名搜尋。輸入時送出會冒泡的 player-search 事件，由列表篩選卡片。手機的搜尋模式在 player-search.mobile.js。 */
export function mount(root) {
    const input = root.querySelector("input");

    function search() {
        const query = input.value;
        root.classList.toggle("player-search--filtering", query.trim() !== "");
        root.dispatchEvent(new CustomEvent("player-search", { bubbles: true, detail: { query } }));
    }

    input.addEventListener("input", search);
    // 舊版 Safari 按清除鈕時只送出 search 事件
    input.addEventListener("search", search);
    // 按「搜尋」時收起螢幕鍵盤，才看得到完整的結果。中文輸入法用 Enter 確認選字，那一下不算：
    // 一般瀏覽器看 isComposing；Safari 在選字結束後才送出 keydown，只能用 keyCode 229 分辨
    input.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.isComposing && event.keyCode !== 229) input.blur();
    });

    // 瀏覽器回到上一頁時會還原輸入的文字
    if (input.value) search();
}
