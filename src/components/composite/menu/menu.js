/** 網站選單：點按鈕開關，點外面或按 Esc 關閉。 */
export function mount(root) {
    const toggle = root.querySelector(".menu__toggle");
    const isOpen = () => root.classList.contains("menu--open");
    const setOpen = (open) => {
        root.classList.toggle("menu--open", open);
        toggle.setAttribute("aria-expanded", String(open));
    };

    toggle.addEventListener("click", () => setOpen(!isOpen()));
    document.addEventListener("click", (event) => {
        if (isOpen() && !root.contains(event.target)) setOpen(false);
    });
    document.addEventListener("keydown", (event) => {
        if (event.key !== "Escape" || !isOpen()) return;
        setOpen(false);
        toggle.focus();
    });
}
