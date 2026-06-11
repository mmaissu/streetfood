import html as html_module

from flask import Flask, Response, jsonify, redirect, render_template, request, url_for
from flask_cors import CORS
import folium

from analytics import build_analytics_payload
from database import db_session
from init_db import init_database

app = Flask(__name__)
CORS(app)

# Центр карты Алматы и стартовый зум (по заданию)
ALMATY_CENTER = [43.2389, 76.8897]
MAP_ZOOM = 12

CATEGORIES = ("Фастфуд", "Лагманная", "Кофейня", "Уличная еда", "Другое")

# URL вкладок боковой панели
PAGE_URLS = {
    "eat": "/eat",
    "rating": "/rating",
    "analytics": "/analytics",
}

REQUIRED_FIELDS = (
    "name",
    "latitude",
    "longitude",
    "culinary_category",
    "average_check",
)


def row_to_dict(row) -> dict:
    """Преобразует строку SQLite в словарь для JSON API."""
    return {
        "id": row["id"],
        "name": row["name"],
        "latitude": row["latitude"],
        "longitude": row["longitude"],
        "culinary_category": row["culinary_category"],
        "average_check": row["average_check"],
        "description": row["description"],
    }


def fetch_places_from_db():
    """
    Загружает все точки из таблицы places.
    Поля: id, name, latitude, longitude, culinary_category, average_check, description.
    """
    with db_session() as conn:
        return conn.execute(
            "SELECT * FROM places ORDER BY id"
        ).fetchall()


def format_price(value: float) -> str:
    """Форматирует средний чек для отображения в поп-апе."""
    return f"{int(value):,}".replace(",", " ") + " ₸"


def build_popup_html(place) -> str:
    """HTML поп-апа маркера с кнопкой построения маршрута."""
    description = html_module.escape(place["description"] or "—")
    name = html_module.escape(place["name"])
    category = html_module.escape(place["culinary_category"])
    lat = place["latitude"]
    lng = place["longitude"]

    return f"""
    <div class="place-popup">
        <div class="place-popup__name">{name}</div>
        <div class="place-popup__meta">{category}</div>
        <div class="place-popup__price">{format_price(place['average_check'])}</div>
        <div class="place-popup__desc">{description}</div>
        <button type="button" class="route-btn"
                data-lat="{lat}" data-lng="{lng}">
            Проложить маршрут
        </button>
    </div>
    """


def generate_folium_map_html() -> str:
    """
    Создаёт интерактивную карту Folium:
    - центр Алматы, зум 12;
    - маркеры всех заведений из SQLite;
    - возвращает готовую HTML-строку для iframe.
    """
    folium_map = folium.Map(location=ALMATY_CENTER, zoom_start=MAP_ZOOM)

    places = fetch_places_from_db()

    for place in places:
        folium.Marker(
            location=[place["latitude"], place["longitude"]],
            popup=folium.Popup(
                build_popup_html(place),
                max_width=300,
            ),
            tooltip=place["name"],
            icon=folium.Icon(color="black", icon="info-sign"),
        ).add_to(folium_map)

    # Если есть точки — подстроить границы карты под все маркеры
    if places:
        folium_map.fit_bounds(
            [[p["latitude"], p["longitude"]] for p in places],
            padding=(30, 30),
        )

    return folium_map.get_root().render()


def inject_routing_into_map(map_html: str, routing_js_url: str) -> str:
    """
    Добавляет Leaflet Routing Machine и скрипт маршрутизации
    в HTML-карту Folium (iframe /map).
    """
    head_assets = """
    <link rel="stylesheet"
          href="https://unpkg.com/leaflet-routing-machine@3.2.12/dist/leaflet-routing-machine.css" />
    <style>
        .place-popup { font-family: Inter, system-ui, sans-serif; min-width: 190px; line-height: 1.45; }
        .place-popup__name { font-size: 14px; font-weight: 600; color: #111; margin-bottom: 4px; }
        .place-popup__meta { font-size: 12px; color: #737373; margin-bottom: 2px; }
        .place-popup__price { font-size: 12px; color: #111; margin-bottom: 6px; }
        .place-popup__desc { font-size: 11px; color: #a3a3a3; margin-bottom: 10px; }
        .route-btn {
            width: 100%; padding: 8px 10px; border: none; border-radius: 6px;
            background: #2463EB; color: #fff; font-size: 12px; font-weight: 500;
            cursor: pointer; font-family: inherit;
        }
        .route-btn:hover { background: #1d4ed8; }
        .leaflet-routing-container { display: none; }
    </style>
    """

    body_assets = f"""
    <script src="https://unpkg.com/leaflet-routing-machine@3.2.12/dist/leaflet-routing-machine.js"></script>
    <script src="{routing_js_url}"></script>
    """

    if "</head>" in map_html:
        map_html = map_html.replace("</head>", head_assets + "</head>", 1)
    if "</body>" in map_html:
        map_html = map_html.replace("</body>", body_assets + "</body>", 1)

    return map_html


def validate_place_payload(data: dict) -> str | None:
    """Проверяет JSON-тело запроса на добавление заведения."""
    if not isinstance(data, dict):
        return "Тело запроса должно быть JSON-объектом."

    missing = [field for field in REQUIRED_FIELDS if field not in data]
    if missing:
        return f"Отсутствуют обязательные поля: {', '.join(missing)}."

    try:
        float(data["latitude"])
        float(data["longitude"])
        float(data["average_check"])
    except (TypeError, ValueError):
        return "latitude, longitude и average_check должны быть числами."

    if not str(data["name"]).strip():
        return "name не может быть пустым."

    if not str(data["culinary_category"]).strip():
        return "culinary_category не может быть пустым."

    return None


def render_app_page(active_tab: str):
    """Общий шаблон приложения с активной вкладкой боковой панели."""
    return render_template(
        "index.html",
        categories=CATEGORIES,
        active_tab=active_tab,
        page_urls=PAGE_URLS,
    )


@app.route("/")
def index():
    """Главная — перенаправление на вкладку «Поесть»."""
    legacy_tab = request.args.get("tab")
    if legacy_tab in PAGE_URLS:
        return redirect(PAGE_URLS[legacy_tab])
    return redirect(PAGE_URLS["eat"])


@app.route("/eat")
def eat_page():
    """Вкладка «Поесть»: форма добавления заведения."""
    return render_app_page("eat")


@app.route("/rating")
def rating_page():
    """Вкладка «Рейтинг»: топ мест и микро-статистика."""
    return render_app_page("rating")


@app.route("/analytics")
def analytics_page():
    """Вкладка «Аналитика»: графики и агрегированные данные."""
    return render_app_page("analytics")


@app.get("/map")
def map_view():
    """Folium-карта в iframe + Leaflet Routing Machine."""
    map_html = generate_folium_map_html()
    routing_js_url = url_for("static", filename="js/map-routing.js")
    map_html = inject_routing_into_map(map_html, routing_js_url)
    return Response(map_html, mimetype="text/html")


@app.get("/api/places")
def get_places():
    """API: список всех заведений в JSON."""
    places = fetch_places_from_db()
    return jsonify([row_to_dict(row) for row in places])


@app.post("/api/places")
def create_place():
    """API: сохранение новой точки в БД (вызывается из формы на главной)."""
    data = request.get_json(silent=True)
    error = validate_place_payload(data)
    if error:
        return jsonify({"error": error}), 400

    with db_session() as conn:
        cursor = conn.execute(
            """
            INSERT INTO places (
                name, latitude, longitude,
                culinary_category, average_check, description
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                str(data["name"]).strip(),
                float(data["latitude"]),
                float(data["longitude"]),
                str(data["culinary_category"]).strip(),
                float(data["average_check"]),
                data.get("description"),
            ),
        )
        place_id = cursor.lastrowid
        row = conn.execute(
            "SELECT * FROM places WHERE id = ?", (place_id,)
        ).fetchone()

    return jsonify(row_to_dict(row)), 201


@app.get("/api/analytics")
def get_analytics():
    """API: полный набор аналитики для Chart.js и таблиц на фронтенде."""
    return jsonify(build_analytics_payload())


if __name__ == "__main__":
    init_database()
    app.run(debug=True, host="0.0.0.0", port=5000)
