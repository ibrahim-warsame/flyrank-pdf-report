"""Fill report.db with the 60 books my A9 scraper collected (data/books.json).

Safe to run twice: it starts by deleting every row, so the result is always exactly one clean copy.
    python seed.py
"""
import json

from db import ROOT, connect

books = json.loads((ROOT / "data" / "books.json").read_text(encoding="utf-8"))

with connect() as conn:
    conn.execute("DELETE FROM books")
    conn.executemany(
        "INSERT INTO books (title, price, rating, url) VALUES (?, ?, ?, ?)",
        [(b["title"], b["price_gbp"], b["rating"], b["product_url"]) for b in books],
    )
    count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]

print(f"seeded {count} books into report.db")
