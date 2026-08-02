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

});