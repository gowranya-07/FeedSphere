
document.addEventListener("DOMContentLoaded", function () {
    console.log("FeedSphere website loaded successfully!");

    const cards = document.querySelectorAll(".feature-box");

    cards.forEach(function (card) {
        card.addEventListener("mouseenter", function () {
            card.style.transition = "0.3s ease";
        });
    });
});
