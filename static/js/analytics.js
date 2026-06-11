/**
 * Аналитика для боковой панели: метрики, графики Chart.js, топ-список.
 */

const CHART_COLORS = [
    "#111111",
    "#404040",
    "#737373",
    "#a3a3a3",
    "#d4d4d4",
    "#525252",
    "#262626",
];

const CHART_FONT = "'Inter', system-ui, sans-serif";
const charts = {};

function chartDefaults() {
    Chart.defaults.font.family = CHART_FONT;
    Chart.defaults.color = "#737373";
    Chart.defaults.borderColor = "#e5e5e5";
}
chartDefaults();

function showError(message) {
    const alert = document.getElementById("analytics-alert");
    if (!alert) return;
    alert.textContent = message;
    alert.classList.remove("d-none");
}

function formatPrice(value) {
    return new Intl.NumberFormat("ru-KZ").format(value) + " ₸";
}

function destroyChart(key) {
    if (charts[key]) {
        charts[key].destroy();
        charts[key] = null;
    }
}

function renderSpatialStats(stats) {
    ["metric-total", "metric-total-2"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.textContent = stats.total_places;
    });

    ["metric-district", "metric-district-2"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.textContent = stats.popular_district;
    });

    const hint = document.getElementById("metric-district-hint");
    if (hint && stats.popular_district_count > 0) {
        hint.textContent = `${stats.popular_district_count} завед.`;
    }
}

function buildDistrictBarChart(labels, values) {
    const canvas = document.getElementById("district-check-chart");
    if (!canvas) return;

    destroyChart("district");

    charts.district = new Chart(canvas, {
        type: "bar",
        data: {
            labels,
            datasets: [{
                label: "Средний чек (₸)",
                data: values,
                backgroundColor: CHART_COLORS,
                borderRadius: 3,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { display: false } },
                y: {
                    beginAtZero: true,
                    grid: { color: "#ebebeb" },
                    ticks: {
                        font: { size: 10 },
                        callback: (v) => v.toLocaleString("ru-KZ"),
                    },
                },
            },
        },
    });
}

function buildCategoryBarChart(labels, values) {
    const canvas = document.getElementById("category-check-chart");
    if (!canvas) return;

    destroyChart("category");

    charts.category = new Chart(canvas, {
        type: "bar",
        data: {
            labels,
            datasets: [{
                data: values,
                backgroundColor: CHART_COLORS.slice().reverse(),
                borderRadius: 3,
            }],
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: {
                    beginAtZero: true,
                    grid: { color: "#ebebeb" },
                    ticks: { font: { size: 10 } },
                },
                y: { grid: { display: false }, ticks: { font: { size: 10 } } },
            },
        },
    });
}

function buildDoughnutChart(categories, percentages, counts) {
    const canvas = document.getElementById("category-share-chart");
    if (!canvas) return;

    destroyChart("share");

    charts.share = new Chart(canvas, {
        type: "doughnut",
        data: {
            labels: categories.map((c, i) => `${c} ${percentages[i]}%`),
            datasets: [{
                data: counts,
                backgroundColor: CHART_COLORS,
                borderWidth: 1,
                borderColor: "#fff",
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: "bottom",
                    labels: { boxWidth: 10, padding: 10, font: { size: 10 } },
                },
            },
        },
    });
}

/** Компактный список топ-5 для вкладки «Рейтинг» */
function renderTopPlacesList(places) {
    const container = document.getElementById("top-places-list");
    if (!container) return;

    if (!places.length) {
        container.innerHTML = '<p class="text-muted small text-center py-3">Нет данных</p>';
        return;
    }

    container.innerHTML = places.map((place, i) => `
        <article class="top-item">
            <span class="top-item__rank">${i + 1}</span>
            <div class="top-item__body">
                <p class="top-item__name">${place.name}</p>
                <p class="top-item__meta">${place.category} · ${place.district || "—"}</p>
            </div>
            <div class="top-item__stats">
                <span class="top-item__rating">${place.rating.toFixed(1)} ★</span>
                <span class="top-item__price">${formatPrice(place.average_check)}</span>
                <button type="button" class="top-item__route"
                        data-lat="${place.latitude}" data-lng="${place.longitude}">
                    Маршрут
                </button>
            </div>
        </article>
    `).join("");

    container.querySelectorAll(".top-item__route").forEach((btn) => {
        btn.addEventListener("click", () => {
            const iframe = document.getElementById("folium-map");
            if (!iframe || !iframe.contentWindow) return;
            iframe.contentWindow.postMessage({
                type: "buildRoute",
                lat: btn.dataset.lat,
                lng: btn.dataset.lng,
            }, "*");
        });
    });
}

function resizeAllCharts() {
    Object.values(charts).forEach((chart) => {
        if (chart) chart.resize();
    });
}

async function loadAnalytics() {
    const response = await fetch("/api/analytics");
    if (!response.ok) throw new Error("Не удалось загрузить аналитику");

    const data = await response.json();

    if (!data.spatial_stats.total_places) {
        showError("В базе пока нет данных.");
        return;
    }

    renderSpatialStats(data.spatial_stats);

    const byDistrict = data.price_analytics.average_check_by_district;
    buildDistrictBarChart(byDistrict.districts, byDistrict.values);

    const byCategory = data.price_analytics.average_check_by_category;
    buildCategoryBarChart(byCategory.categories, byCategory.values);

    const dist = data.popularity.category_distribution;
    buildDoughnutChart(dist.categories, dist.percentages, dist.counts);

    renderTopPlacesList(data.popularity.top_places);
}

window.addEventListener("analytics:resize", resizeAllCharts);
window.addEventListener("sidebar:toggle", () => {
    setTimeout(resizeAllCharts, 320);
});

loadAnalytics().catch(() => {
    showError("Сервер недоступен.");
});
