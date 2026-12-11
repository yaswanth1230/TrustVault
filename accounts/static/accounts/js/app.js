document.addEventListener("DOMContentLoaded", () => {
    const menu = document.getElementById("menu-toggle");
    const sidebar = document.getElementById("sidebar");

    if (menu && sidebar) {
        menu.addEventListener("click", () => {
            const open = sidebar.classList.toggle("open");
            menu.setAttribute("aria-expanded", String(open));
        });

        document.addEventListener("click", event => {
            if (!sidebar.contains(event.target) &&
                !menu.contains(event.target)) {
                sidebar.classList.remove("open");
                menu.setAttribute("aria-expanded", "false");
            }
        });

        document.addEventListener("keydown", event => {
            if (event.key === "Escape") {
                sidebar.classList.remove("open");
                menu.setAttribute("aria-expanded", "false");
            }
        });
    }
});


document.addEventListener("DOMContentLoaded", () => {

    function filterTable(id) {
        const table = document.getElementById(id);
        if (!table) return;

        const search = document.querySelector(
            '[data-search="' + id + '"]'
        );

        const filter = document.querySelector(
            '[data-filter="' + id + '"]'
        );

        const query = search ? search.value.toLowerCase().trim() : "";
        const permission = filter ? filter.value : "";

        table.querySelectorAll("[data-document-row]").forEach(row => {
            const matchesSearch =
                row.textContent.toLowerCase().includes(query);

            const matchesPermission =
                !permission || row.dataset.permission === permission;

            row.hidden = !(matchesSearch && matchesPermission);
        });
    }

    document.querySelectorAll("[data-search]").forEach(input => {
        input.addEventListener("input", () => {
            filterTable(input.dataset.search);
        });
    });

    document.querySelectorAll("[data-filter]").forEach(select => {
        select.addEventListener("change", () => {
            filterTable(select.dataset.filter);
        });
    });

    document.querySelectorAll("form[data-confirm]").forEach(form => {
        form.addEventListener("submit", event => {
            if (!window.confirm(form.dataset.confirm)) {
                event.preventDefault();
            }
        });
    });

});


// TrustVault document viewer and navigation

document.addEventListener("DOMContentLoaded", () => {

    const selector = document.getElementById("page-selector");

    if (selector) {
        selector.addEventListener("change", () => {
            const page = document.getElementById(
                "page-" + selector.value
            );

            if (page) {
                page.scrollIntoView({behavior: "smooth"});
            }
        });
    }

    function updateNavigation() {

        document.querySelectorAll(".sidebar-nav a").forEach(link => {

            const url = new URL(link.href);

            const active =
                url.pathname === window.location.pathname &&
                url.hash === window.location.hash;

            link.classList.toggle("active", active);

            if (active) {
                link.setAttribute("aria-current", "location");
            } else {
                link.removeAttribute("aria-current");
            }

        });

    }

    updateNavigation();

    window.addEventListener("hashchange", updateNavigation);

});


// OTP resend countdown
document.addEventListener("DOMContentLoaded", function () {
    const button = document.querySelector("[data-resend-otp]");

    if (!button) return;

    let remaining = 60;

    button.disabled = true;
    button.textContent = `Resend Code (${remaining}s)`;

    const timer = setInterval(function () {
        remaining--;

        if (remaining <= 0) {
            clearInterval(timer);
            button.disabled = false;
            button.textContent = "Resend Code";
        } else {
            button.textContent = `Resend Code (${remaining}s)`;
        }
    }, 1000);
});
