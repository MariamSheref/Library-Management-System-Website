// ===============================
// BookLore - main.js
// ===============================

document.addEventListener("DOMContentLoaded", function () {

    // ===============================
    // Search Books
    // ===============================

    const searchInput = document.getElementById("searchInput");

    if (searchInput) {

        searchInput.addEventListener("keyup", function () {

            const searchValue = searchInput.value.toLowerCase();

            const books = document.querySelectorAll(".book");

            books.forEach(function (book) {

                const text = book.innerText.toLowerCase();

                if (text.includes(searchValue)) {
                    book.style.display = "";
                } else {
                    book.style.display = "none";
                }

            });

        });

    }

    // ===============================
    // Horizontal book row scrolling
    // ===============================

    const scrollers = document.querySelectorAll(".books-scroller");

    scrollers.forEach(function (scroller) {

        const track = scroller.querySelector(".books-grid");
        const prevBtn = scroller.querySelector(".scroll-arrow.prev");
        const nextBtn = scroller.querySelector(".scroll-arrow.next");

        if (!track || !prevBtn || !nextBtn) return;

        function scrollAmount() {
            // scroll roughly one "page" of visible cards at a time
            return track.clientWidth * 0.8;
        }

        function updateArrows() {
            const maxScroll = track.scrollWidth - track.clientWidth - 1;
            prevBtn.disabled = track.scrollLeft <= 0;
            nextBtn.disabled = track.scrollLeft >= maxScroll || maxScroll <= 0;
        }

        prevBtn.addEventListener("click", function () {
            track.scrollBy({ left: -scrollAmount(), behavior: "smooth" });
        });

        nextBtn.addEventListener("click", function () {
            track.scrollBy({ left: scrollAmount(), behavior: "smooth" });
        });

        track.addEventListener("scroll", updateArrows);
        window.addEventListener("resize", updateArrows);

        updateArrows();
    });

    // ===============================
    // Payment method toggle (borrow + subscribe checkout pages)
    // ===============================

    const paymentRadios = document.querySelectorAll('input[name="payment_method"]');
    const cardFields = document.getElementById('cardFields');
    const paypalNote = document.getElementById('paypalNote');
    const cashNote = document.getElementById('cashNote');

    function updatePaymentUI() {
        const selected = document.querySelector('input[name="payment_method"]:checked');
        if (!selected) return;

        if (cardFields) cardFields.style.display = selected.value === 'visa' ? 'block' : 'none';
        if (paypalNote) paypalNote.style.display = selected.value === 'paypal' ? 'block' : 'none';
        if (cashNote) cashNote.style.display = selected.value === 'cash' ? 'block' : 'none';
    }

    if (paymentRadios.length) {
        paymentRadios.forEach(function (radio) {
            radio.addEventListener('change', updatePaymentUI);
        });
        updatePaymentUI();
    }

});

// ===============================
// Sidebar / hamburger menu (single source of truth)
// ===============================

const menuIcon = document.getElementById("menuIcon");
const sidebar = document.getElementById("sidebar");
const overlay = document.getElementById("overlay");

menuIcon.addEventListener("click", () => {

    sidebar.classList.toggle("open");
    overlay.classList.toggle("show");

});

overlay.addEventListener("click", () => {

    sidebar.classList.remove("open");
    overlay.classList.remove("show");

});

document.addEventListener("click", (e) => {

    if (
        !sidebar.contains(e.target) &&
        !menuIcon.contains(e.target)
    ) {
        sidebar.classList.remove("open");
        overlay.classList.remove("show");
    }

});