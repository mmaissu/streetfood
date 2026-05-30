const CHART_COLORS = [
    "#e85d04",
    "#f48c06",
    "#faa307",
    "#52b788",
    "#40916c",
    "#4cc9f0",
    "#7209b7",
];

let avgCheckChart = null;
let placesCountChart = null;

function showError(message) {
    const alert = document.getElementById("analytics-alert");
    alert.textContent = message;
    alert.classList.remove("d-none");
}

function buildBarChart(labels, values) {
    const ctx = document.getElementById("avg-check-chart");

    if (avgCheckChart) {
        avgCheckChart.destroy();
    }

    avgCheckChart = new Chart(ctx, {
        type: "bar",
        data: {
            labels,
            datasets: [{
                label: "Средний чек (₸)",
                data: values,
                backgroundColor: CHART_COLORS,
                borderRadius: 6,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: (value) => value.toLocaleString("ru-KZ") + " ₸",
                    },
                },
            },
        },
    });
}

function buildPieChart(labels, values) {
    const ctx = document.getElementById("places-count-chart");

    if (placesCountChart) {
        placesCountChart.destroy();
    }

    placesCountChart = new Chart(ctx, {
        type: "pie",
        data: {
            labels,
            datasets: [{
                data: values,
                backgroundColor: CHART_COLORS,
                borderWidth: 2,
                borderColor: "#fff",
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: "bottom",
                },
            },
        },
    });
}

async function loadAnalytics() {
    const response = await fetch("/api/analytics");
    if (!response.ok) {
        throw new Error("Не удалось загрузить аналитику");
    }

    const data = await response.json();
    const avgData = data.average_check_by_category;
    const countData = data.places_count_by_category;

    if (!avgData.categories.length) {
        showError("В базе пока нет данных для построения графиков.");
        return;
    }

    buildBarChart(avgData.categories, avgData.values);
    buildPieChart(countData.categories, countData.values);
}

loadAnalytics().catch(() => {
    showError("Сервер недоступен. Запустите приложение и обновите страницу.");
});
