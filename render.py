"""Render: you do not draw a PDF, you write a web page and ask a browser to print it.

    python render.py        # writes reports/test.pdf from the live database
"""
from datetime import date
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright

from report_data import get_all_books, get_report_data

ROOT = Path(__file__).resolve().parent
REPORTS_DIR = ROOT / "reports"

STARS = {1: "★☆☆☆☆", 2: "★★☆☆☆", 3: "★★★☆☆", 4: "★★★★☆", 5: "★★★★★"}

CSS = """
@page { size: A4; margin: 18mm 16mm 20mm; }
body { font-family: "Segoe UI", Arial, sans-serif; color: #1d2330; font-size: 10.5pt; }
h1 { font-size: 20pt; margin: 0 0 2mm; }
.sub { color: #5b6475; margin: 0 0 8mm; }
h2 { font-size: 12.5pt; margin: 9mm 0 3mm; }
.totals { display: flex; gap: 6mm; }
.total { flex: 1; border: 1px solid #d5dae3; border-radius: 3mm; padding: 4mm 5mm; }
.total b { display: block; font-size: 22pt; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: 2mm 2.5mm; border-bottom: 1px solid #e3e7ee; vertical-align: top; }
th { background: #f1f3f7; font-size: 9.5pt; }
td.num, th.num { text-align: right; white-space: nowrap; }
.stars { color: #b7791f; white-space: nowrap; }
/* The classic trap: a long table crosses a page break and slices a row in half.
   Keep every row whole, and repeat the header row on each new page. */
tr { break-inside: avoid; }
thead { display: table-header-group; }
"""


def money(value: float) -> str:
    return f"£{value:,.2f}"


def build_html(data: dict, books: list[dict], today: date) -> str:
    top = "".join(
        f"<tr><td>{i}</td><td>{escape(b['title'])}</td><td class='num'>{money(b['price'])}</td>"
        f"<td class='stars'>{STARS[b['rating']]}</td></tr>"
        for i, b in enumerate(data["top_5_most_expensive"], start=1)
    )
    ratings = "".join(
        f"<tr><td class='stars'>{STARS[r['rating']]}</td><td class='num'>{r['books']}</td>"
        f"<td class='num'>{money(r['average_price'])}</td></tr>"
        for r in data["books_per_rating"]
    )
    every_book = "".join(
        f"<tr><td class='num'>{i}</td><td>{escape(b['title'])}</td><td class='num'>{money(b['price'])}</td>"
        f"<td class='stars'>{STARS[b['rating']]}</td></tr>"
        for i, b in enumerate(books, start=1)
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Bookstore report {today}</title><style>{CSS}</style></head>
<body>
  <h1>Bookstore report</h1>
  <p class="sub">{today:%A %d %B %Y} · {data['total_books']} books scraped from books.toscrape.com</p>

  <div class="totals">
    <div class="total">Books in the catalogue<b>{data['total_books']}</b></div>
    <div class="total">Average price<b>{money(data['average_price'])}</b></div>
  </div>

  <h2>Top 5 most expensive books</h2>
  <table><thead><tr><th>#</th><th>Title</th><th class="num">Price</th><th>Rating</th></tr></thead>
  <tbody>{top}</tbody></table>

  <h2>Books per star rating</h2>
  <table><thead><tr><th>Rating</th><th class="num">Books</th><th class="num">Average price</th></tr></thead>
  <tbody>{ratings}</tbody></table>

  <h2>Every book</h2>
  <table><thead><tr><th class="num">#</th><th>Title</th><th class="num">Price</th><th>Rating</th></tr></thead>
  <tbody>{every_book}</tbody></table>
</body></html>"""


def render_pdf(html: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(html, wait_until="load")
        page.pdf(path=str(path), format="A4", print_background=True,
                 display_header_footer=True, header_template="<span></span>",
                 footer_template="<div style='font-size:8pt;width:100%;text-align:center;color:#888'>"
                                 "Page <span class='pageNumber'></span> of <span class='totalPages'></span></div>")
        browser.close()
    return path


def make_report(path: Path) -> Path:
    """The whole pipeline: query -> render -> file on disk."""
    return render_pdf(build_html(get_report_data(), get_all_books(), date.today()), path)


if __name__ == "__main__":
    out = make_report(REPORTS_DIR / "test.pdf")
    print(f"wrote {out}")
