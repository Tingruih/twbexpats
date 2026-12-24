// 內嵌在 <head>、在內容繪製之前執行：依網址與螢幕寬度設定 <html> 的狀態，
// 首次顯示就是正確的分頁、角色與裝置。之後的變更由 state.js 處理。
// 這支檔案經由 Jinja include，內容不可出現兩個連續的大括號，也不能是 module。
(function () {
    var html = document.documentElement;
    var params = new URLSearchParams(location.search);

    function pick(name, allowed) {
        var value = params.get(name);
        var list = (allowed || "").split(" ");
        if (value && list.indexOf(value) !== -1) html.dataset[name] = value;
    }

    pick("tab", html.dataset.tabs);
    pick("role", html.dataset.roles);
    // 768px 是手機版面的分界，與 render/assets.py 的 MOBILE_QUERY、core/state.js 相同
    html.dataset.layout = matchMedia("(max-width: 768px)").matches ? "mobile" : "desktop";
})();
