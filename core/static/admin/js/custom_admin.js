document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".module").forEach(card => {
        card.style.transition = "all .25s ease";
        card.addEventListener("mouseenter", () => {
            card.style.transform = "translateY(-4px)";
        });
        card.addEventListener("mouseleave", () => {
            card.style.transform = "translateY(0)";
        });
    });
});
