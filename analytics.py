"""
Модуль агрегации аналитических данных из SQLite.
Используется эндпоинтом GET /api/analytics.
"""

from database import db_session


def get_average_check_by_district():
    """
    Ценовая аналитика: средний чек стрит-фуда по районам Алматы.
    SQL: GROUP BY district + AVG(average_check).
    """
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT
                district,
                ROUND(AVG(average_check), 2) AS avg_check,
                COUNT(*) AS places_count
            FROM places
            WHERE district IS NOT NULL AND district != ''
            GROUP BY district
            ORDER BY avg_check DESC
            """
        ).fetchall()

    return {
        "districts": [row["district"] for row in rows],
        "values": [row["avg_check"] for row in rows],
        "places_count": [row["places_count"] for row in rows],
    }


def get_average_check_by_category():
    """Средний чек по кулинарным категориям (лагманные, фастфуд и т.д.)."""
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT
                culinary_category,
                ROUND(AVG(average_check), 2) AS avg_check
            FROM places
            GROUP BY culinary_category
            ORDER BY avg_check DESC
            """
        ).fetchall()

    return {
        "categories": [row["culinary_category"] for row in rows],
        "values": [row["avg_check"] for row in rows],
    }


def get_category_distribution():
    """
    Рейтинг и популярность: доля типов заведений в базе (%).
    SQL: COUNT + вычисление процента от общего числа точек.
    """
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT
                culinary_category,
                COUNT(*) AS places_count
            FROM places
            GROUP BY culinary_category
            ORDER BY places_count DESC
            """
        ).fetchall()

        total = conn.execute("SELECT COUNT(*) FROM places").fetchone()[0]

    categories = [row["culinary_category"] for row in rows]
    counts = [row["places_count"] for row in rows]
    percentages = [
        round((count / total) * 100, 1) if total else 0
        for count in counts
    ]

    return {
        "categories": categories,
        "counts": counts,
        "percentages": percentages,
        "total": total,
    }


def get_top_places(limit: int = 5):
    """
    Топ-N лучших мест по оценке пользователей.
    Сортировка: rating DESC, затем reviews_count DESC.
    """
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                name,
                latitude,
                longitude,
                culinary_category,
                district,
                average_check,
                rating,
                reviews_count
            FROM places
            ORDER BY rating DESC, reviews_count DESC, name ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [
        {
            "id": row["id"],
            "name": row["name"],
            "latitude": row["latitude"],
            "longitude": row["longitude"],
            "category": row["culinary_category"],
            "district": row["district"],
            "average_check": row["average_check"],
            "rating": row["rating"],
            "reviews_count": row["reviews_count"],
        }
        for row in rows
    ]


def get_spatial_stats():
    """
    Пространственная статистика:
    - общее число точек в базе;
    - самый популярный район (максимум заведений).
    """
    with db_session() as conn:
        total_places = conn.execute(
            "SELECT COUNT(*) FROM places"
        ).fetchone()[0]

        top_district = conn.execute(
            """
            SELECT district, COUNT(*) AS places_count
            FROM places
            WHERE district IS NOT NULL AND district != ''
            GROUP BY district
            ORDER BY places_count DESC, district ASC
            LIMIT 1
            """
        ).fetchone()

    popular_district = top_district["district"] if top_district else "—"
    popular_district_count = top_district["places_count"] if top_district else 0

    return {
        "total_places": total_places,
        "popular_district": popular_district,
        "popular_district_count": popular_district_count,
    }


def build_analytics_payload():
    """Собирает полный JSON-ответ для страницы аналитики."""
    distribution = get_category_distribution()
    by_category = get_average_check_by_category()

    return {
        "price_analytics": {
            "average_check_by_district": get_average_check_by_district(),
            "average_check_by_category": by_category,
        },
        "popularity": {
            "category_distribution": distribution,
            "top_places": get_top_places(limit=5),
        },
        "spatial_stats": get_spatial_stats(),
        # Обратная совместимость со старым форматом API
        "average_check_by_category": by_category,
        "places_count_by_category": {
            "categories": distribution["categories"],
            "values": distribution["counts"],
        },
    }
