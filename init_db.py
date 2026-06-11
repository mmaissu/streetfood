import os
import sqlite3

from config import DATABASE_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS places (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    culinary_category TEXT NOT NULL,
    average_check REAL NOT NULL,
    description TEXT,
    district TEXT,
    rating REAL DEFAULT 4.0,
    reviews_count INTEGER DEFAULT 0
);
"""

# name, lat, lng, category, price, description, district, rating, reviews_count
SAMPLE_PLACES = [
    (
        "Лагманная у Дворца",
        43.238949,
        76.889709,
        "Лагманная",
        1200,
        "Домашний лагман и самса рядом с центром.",
        "Алмалинский",
        4.8,
        124,
    ),
    (
        "Burger Point",
        43.222015,
        76.851248,
        "Фастфуд",
        1800,
        "Бургеры и картофель фри, популярно среди студентов.",
        "Бостандыкский",
        4.5,
        89,
    ),
    (
        "Coffee Lab",
        43.256670,
        76.928611,
        "Кофейня",
        1500,
        "Кофе to-go и десерты между парами.",
        "Медеуский",
        4.7,
        56,
    ),
    (
        "Шаурма на Абая",
        43.243500,
        76.956200,
        "Фастфуд",
        900,
        "Быстрая шаурма недалеко от общежитий.",
        "Алмалинский",
        4.3,
        210,
    ),
    (
        "Пельменная №1",
        43.210800,
        76.872400,
        "Лагманная",
        1100,
        "Пельмени и супы по студенческим ценам.",
        "Ауэзовский",
        4.6,
        73,
    ),
    (
        "Doner House",
        43.235100,
        76.912300,
        "Уличная еда",
        950,
        "Донеры и хот-доги у остановки.",
        "Бостандыкский",
        4.4,
        145,
    ),
    (
        "Street Burger",
        43.248900,
        76.845600,
        "Фастфуд",
        1600,
        "Сочные бургеры в стиле street food.",
        "Ауэзовский",
        4.2,
        67,
    ),
]


def migrate_schema(conn: sqlite3.Connection) -> None:
    """Добавляет новые колонки в существующую БД (район, рейтинг, отзывы)."""
    columns = {row[1] for row in conn.execute("PRAGMA table_info(places)")}

    if "district" not in columns:
        conn.execute("ALTER TABLE places ADD COLUMN district TEXT")

    if "rating" not in columns:
        conn.execute("ALTER TABLE places ADD COLUMN rating REAL DEFAULT 4.0")

    if "reviews_count" not in columns:
        conn.execute("ALTER TABLE places ADD COLUMN reviews_count INTEGER DEFAULT 0")


# Обновление метаданных для уже существующих записей после миграции схемы
METADATA_BY_NAME = {
    "Лагманная у Дворца": ("Алмалинский", 4.8, 124),
    "Burger Point": ("Бостандыкский", 4.5, 89),
    "Coffee Lab": ("Медеуский", 4.7, 56),
    "Шаурма на Абая": ("Алмалинский", 4.3, 210),
    "Пельменная №1": ("Ауэзовский", 4.6, 73),
    "Doner House": ("Бостандыкский", 4.4, 145),
    "Street Burger": ("Ауэзовский", 4.2, 67),
}


def backfill_metadata(conn: sqlite3.Connection) -> None:
    """Заполняет район, рейтинг и отзывы для старых записей без этих полей."""
    for name, (district, rating, reviews) in METADATA_BY_NAME.items():
        conn.execute(
            """
            UPDATE places
            SET district = ?, rating = ?, reviews_count = ?
            WHERE name = ?
              AND (district IS NULL OR district = '' OR rating IS NULL)
            """,
            (district, rating, reviews, name),
        )


def seed_missing_samples(conn: sqlite3.Connection) -> None:
    """Добавляет новые тестовые точки, если их ещё нет в БД."""
    for place in SAMPLE_PLACES:
        exists = conn.execute(
            "SELECT 1 FROM places WHERE name = ?", (place[0],)
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO places (
                    name, latitude, longitude, culinary_category,
                    average_check, description, district, rating, reviews_count
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                place,
            )


def seed_places(conn: sqlite3.Connection) -> None:
    """Заполняет БД тестовыми точками, если таблица пуста."""
    count = conn.execute("SELECT COUNT(*) FROM places").fetchone()[0]
    if count == 0:
        conn.executemany(
            """
            INSERT INTO places (
                name, latitude, longitude, culinary_category,
                average_check, description, district, rating, reviews_count
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            SAMPLE_PLACES,
        )


def init_database(seed: bool = True) -> None:
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.execute(SCHEMA)
        migrate_schema(conn)

        if seed:
            seed_places(conn)
            backfill_metadata(conn)
            seed_missing_samples(conn)

        conn.commit()


if __name__ == "__main__":
    init_database()
    print(f"Database initialized: {DATABASE_PATH}")
