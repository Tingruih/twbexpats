/** 手機的「顯示更多」：展開後不再收合。 */
export function mount(root) {
    root.querySelector("button")?.addEventListener("click", (event) => {
        root.classList.add("timeline--expanded");
        event.currentTarget.remove();
    });
}
