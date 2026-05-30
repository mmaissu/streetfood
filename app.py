from flask import Flask, Response, jsonify, render_template, request
from flask_cors import CORS
import folium

from database import db_session
from init_db import init_database

app = Flask(__name__)
CORS(app)

# Центр карты Алматы и стартовый зум (по заданию)
ALMATY_CENTER = [43.2389, 76.8897]
MAP_ZOOM = 12

CATEGORIES = ("Фастфуд", "Лагманная", "Кофейня", "Уличная еда", "Другое")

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
    """HTML-содержимое всплывающего окна маркера Folium."""
    description = place["description"] or "—"
    return f"""
    <div style="font-family: sans-serif; min-width: 180px;">
        <strong style="font-size: 15px;">{place['name']}</strong><br>
        <span style="color: #6c757d;">Категория:</span> {place['culinary_category']}<br>
        <span style="color: #6c757d;">Средний чек:</span> {format_price(place['average_check'])}<br>
        <span style="color: #6c757d;">Описание:</span> {description}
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
            icon=folium.Icon(color="orange", icon="info-sign"),
        ).add_to(folium_map)

    # Если есть точки — подстроить границы карты под все маркеры
    if places:
        folium_map.fit_bounds(
            [[p["latitude"], p["longitude"]] for p in places],
            padding=(30, 30),
        )

    return folium_map.get_root().render()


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


@app.get("/")
def index():
    """Главная страница: iframe с картой Folium и форма добавления."""
    return render_template("index.html", categories=CATEGORIES)


@app.get("/map")
def map_view():
    """Отдаёт сгенерированную Folium-карту для встраивания в iframe."""
    map_html = generate_folium_map_html()
    return Response(map_html, mimetype="text/html")


@app.get("/analytics")
def analytics_page():
    """Страница аналитики (Chart.js + /api/analytics)."""
    return render_template("analytics.html")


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
    """API: агрегированные данные для графиков Chart.js."""
    with db_session() as conn:
        by_category = conn.execute(
            """
            SELECT
                culinary_category,
                COUNT(*) AS places_count,
                ROUND(AVG(average_check), 2) AS avg_check
            FROM places
            GROUP BY culinary_category
            ORDER BY culinary_category
            """
        ).fetchall()

    categories = [row["culinary_category"] for row in by_category]
    places_count = [row["places_count"] for row in by_category]
    average_check = [row["avg_check"] for row in by_category]

    return jsonify(
        {
            "average_check_by_category": {
                "categories": categories,
                "values": average_check,
            },
            "places_count_by_category": {
                "categories": categories,
                "values": places_count,
            },
        }
    )


if __name__ == "__main__":
    init_database()
    app.run(debug=True, host="0.0.0.0", port=5000)
