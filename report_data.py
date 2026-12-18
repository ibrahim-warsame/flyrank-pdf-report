"""Boring SQL is 80% of reporting: 60 rows in, four answers out."""
from db import connect

TOTAL_BOOKS = "SELECT COUNT(*) AS total_books FROM books"

AVERAGE_PRICE = "SELECT ROUND(AVG(price), 2) AS average_price FROM books"

TOP_5_EXPENSIVE = """
SELECT title, price, rating
FROM books
ORDER BY price DESC, title
LIMIT 5
"""

BOOKS_PER_RATING = """
SELECT rating, COUNT(*) AS books, ROUND(AVG(price), 2) AS average_price
FROM books
GROUP BY rating
ORDER BY rating DESC
"""


def get_report_data() -> dict:
    with connect() as conn:
        return {
            "total_books": conn.execute(TOTAL_BOOKS).fetchone()["total_books"],
            "average_price": conn.execute(AVERAGE_PRICE).fetchone()["average_price"],
            "top_5_most_expensive": [dict(r) for r in conn.execute(TOP_5_EXPENSIVE)],
            "books_per_rating": [dict(r) for r in conn.execute(BOOKS_PER_RATING)],
        }


def get_all_books() -> list[dict]:
    """The long table at the bottom of the report."""
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT title, price, rating FROM books ORDER BY title")]
