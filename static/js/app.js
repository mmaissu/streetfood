/**
 * UI приложения: сворачивание sidebar, отправка формы.
 * Маршрутизация — серверная (Flask): /eat, /rating, /analytics.
 */

const shell = document.getElementById("app-shell");
const toggleBtn = document.getElementById("sidebar-toggle");
const toggleIcon = document.getElementById("sidebar-toggle-icon");

// ── Сворачивание боковой панели ──
toggleBtn.addEventListener("click", () => {
    const collapsed = shell.classList.toggle("is-collapsed");
    toggleIcon.className = collapsed ? "bi bi-chevron-right" : "bi bi-chevron-left";
    toggleBtn.setAttribute(
        "aria-label",
        collapsed ? "Развернуть панель" : "Свернуть панель"
    );
    window.dispatchEvent(new Event("sidebar:toggle"));
});

// Перерисовка графиков при открытии вкладки «Аналитика»
if (window.APP_ACTIVE_TAB === "analytics") {
    window.addEventListener("load", () => {
        window.dispatchEvent(new Event("analytics:resize"));
    });
}

// ── Отправка формы на POST /api/places ──
const placeForm = document.getElementById("place-form");
if (placeForm) {
    placeForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const alertBox = document.getElementById("form-alert");
        alertBox.classList.add("d-none");

        const payload = {
            name: document.getElementById("name").value.trim(),
            culinary_category: document.getElementById("culinary_category").value,
            average_check: Number(document.getElementById("average_check").value),
            latitude: Number(document.getElementById("latitude").value),
            longitude: Number(document.getElementById("longitude").value),
            description: document.getElementById("description").value.trim() || null,
        };

        try {
            const response = await fetch("/api/places", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });

            const data = await response.json();

            if (!response.ok) {
                alertBox.textContent = data.error || "Ошибка при сохранении";
                alertBox.classList.remove("d-none");
                return;
            }

            // Остаёмся на /eat и обновляем карту
            window.location.href = "/eat";
        } catch {
            alertBox.textContent = "Сервер недоступен.";
            alertBox.classList.remove("d-none");
        }
    });
}
