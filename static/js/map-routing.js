/**
 * Маршрутизация на карте Folium/Leaflet через Leaflet Routing Machine.
 * Точка А — геолокация пользователя (или центр Алматы).
 * Точка Б — координаты заведения из поп-апа или postMessage.
 */

(function () {
    "use strict";

    const DEFAULT_CENTER = [43.2389, 76.8897];
    let userLocation = L.latLng(DEFAULT_CENTER[0], DEFAULT_CENTER[1]);
    let routingControl = null;
    let geolocationReady = false;

    /** Находит экземпляр Leaflet-карты, созданной Folium */
    function getMapInstance() {
        return Object.values(window).find(
            (value) => value && typeof value.setView === "function" && value._leaflet_id
        );
    }

    /** Определяем местоположение пользователя (Точка А) */
    function initGeolocation() {
        if (!navigator.geolocation) {
            geolocationReady = true;
            return;
        }

        navigator.geolocation.getCurrentPosition(
            (position) => {
                userLocation = L.latLng(
                    position.coords.latitude,
                    position.coords.longitude
                );
                geolocationReady = true;
            },
            () => {
                // Доступ запрещён — используем центр Алматы
                userLocation = L.latLng(DEFAULT_CENTER[0], DEFAULT_CENTER[1]);
                geolocationReady = true;
            },
            { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 }
        );
    }

    /** Строит маршрут от пользователя до заведения (Точка Б) */
    function buildRoute(placeLat, placeLng) {
        const map = getMapInstance();
        if (!map) {
            console.warn("Leaflet map not found");
            return;
        }

        const destination = L.latLng(placeLat, placeLng);

        if (routingControl) {
            map.removeControl(routingControl);
            routingControl = null;
        }

        routingControl = L.Routing.control({
            waypoints: [userLocation, destination],
            router: L.Routing.osrmv1({
                serviceUrl: "https://router.project-osrm.org/route/v1",
            }),
            lineOptions: {
                styles: [{ color: "#2463EB", weight: 5, opacity: 0.85 }],
            },
            createMarker: function () {
                return null;
            },
            show: true,
            addWaypoints: false,
            draggableWaypoints: false,
            fitSelectedRoutes: true,
            showAlternatives: false,
        }).addTo(map);

        map.fitBounds(L.latLngBounds([userLocation, destination]), { padding: [60, 60] });
    }

    /** Клик по кнопке «Проложить маршрут» в поп-апе маркера */
    document.addEventListener("click", (event) => {
        const button = event.target.closest(".route-btn");
        if (!button) return;

        event.preventDefault();
        event.stopPropagation();

        const lat = parseFloat(button.dataset.lat);
        const lng = parseFloat(button.dataset.lng);

        if (Number.isNaN(lat) || Number.isNaN(lng)) return;

        const run = () => buildRoute(lat, lng);
        geolocationReady ? run() : setTimeout(run, 500);
    });

    /** Маршрут из боковой панели (вкладка «Рейтинг») */
    window.addEventListener("message", (event) => {
        if (!event.data || event.data.type !== "buildRoute") return;

        const lat = parseFloat(event.data.lat);
        const lng = parseFloat(event.data.lng);
        if (Number.isNaN(lat) || Number.isNaN(lng)) return;

        const run = () => buildRoute(lat, lng);
        geolocationReady ? run() : setTimeout(run, 500);
    });

    initGeolocation();
})();
