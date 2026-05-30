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
    description TEXT
);
"""

SAMPLE_PLACES = [
    (
        "Лагманная у Дворца",
        43.238949,
        76.889709,
        "Лагманная",
        1200,
        "Домашний лагман и самса рядом с центром.",
    ),
    (
        "Burger Point",
        43.222015,
        76.851248,
        "Фастфуд",
        1800,
        "Бургеры и картофель фри, популярно среди студентов.",
    ),
    (
        "Coffee Lab",
        43.256670,
        76.928611,
        "Кофейня",
        1500,
        "Кофе to-go и десерты между парами.",
    ),
    (
        "Шаурма на Абая",
        43.243500,
        76.956200,
        "Фастфуд",
        900,
        "Быстрая шаурма недалеко от общежитий.",
    ),
    (
        "Пельменная №1",
        43.210800,
        76.872400,
        "Лагманная",
        1100,
        "Пельмени и супы по студенческим ценам.",
    ),
]


def init_database(seed: bool = True) -> None:
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.execute(SCHEMA)

        if seed:
            count = conn.execute("SELECT COUNT(*) FROM places").fetchone()[0]
            if count == 0:
                conn.executemany(
                    """
                    INSERT INTO places (
                        name, latitude, longitude,
                        culinary_category, average_check, description
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    SAMPLE_PLACES,
                )

        conn.commit()


if __name__ == "__main__":
    init_database()
    print(f"Database initialized: {DATABASE_PATH}")
