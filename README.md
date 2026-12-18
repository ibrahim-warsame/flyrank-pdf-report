# PDF report generator

FlyRank AI Internship, Backend track, assignment **BE-08 (A8)**. Python lane: FastAPI + SQLite + Playwright.

A small API that turns a database into a downloadable PDF report: one set of SQL queries shapes the data, an HTML template turns the numbers into a page, headless Chromium prints that page to PDF, the file is saved on disk, and the client downloads it by link.

**Dataset: Option B, the bookstore.** The 60 validated books my A9 polite scraper collected from books.toscrape.com ([flyrank-polite-scraper](https://github.com/ibrahim-warsame/flyrank-polite-scraper)), copied to `data/books.json`.

## Run it

```bash
pip install -r requirements.txt
playwright install chromium        # once, about a minute
python seed.py                     # creates report.db with the 60 books (safe to run twice)
uvicorn main:app --port 8000
```

Then:

```bash
curl -X POST http://localhost:8000/reports
curl -o my-report.pdf http://localhost:8000/reports/<id>/file
```

`report.db` and `reports/` are generated, so they are in `.gitignore`; `seed.py` is their recipe.

## Endpoints

| Method | Path | Answer |
|---|---|---|
| GET | `/health` | 200 `{"status":"ok"}` |
| POST | `/reports` | runs query → render → store inside the request. **201** `{"id","created_at","file"}` for a new report; **200** with the same id if a report already exists today; body `{"force": true}` makes a new one anyway |
| GET | `/reports/{id}` | the record with its file link; unknown id → **404** |
| GET | `/reports/{id}/file` | the PDF itself, streamed from disk. The only endpoint that moves the bytes |

## The aggregation SQL

From [report_data.py](report_data.py). One function, `get_report_data()`, runs these four and returns one dict.

```sql
-- 1. total number of books
SELECT COUNT(*) AS total_books FROM books;

-- 2. average price
SELECT ROUND(AVG(price), 2) AS average_price FROM books;

-- 3. top 5 most expensive books
SELECT title, price, rating
FROM books
ORDER BY price DESC, title
LIMIT 5;

-- 4. number of books per star rating
SELECT rating, COUNT(*) AS books, ROUND(AVG(price), 2) AS average_price
FROM books
GROUP BY rating
ORDER BY rating DESC;
```

`python check_report.py` prints the result. Checked by hand: the five rating groups add up to 60 (14 + 10 + 13 + 8 + 15), the most expensive book (£57.31) matches `MAX(price)`, and the average (£35.00) matches the sum of all prices in `books.json` (£2,100.16) divided by 60.

## Proof: generate, then download by link

```text
$ time curl -s -i -X POST http://localhost:8000/reports
HTTP/1.1 201 Created
content-type: application/json

{"id":"bae9a69012","created_at":"2026-12-19T00:03:50+03:00","file":"/reports/bae9a69012/file"}
real	0m1.626s

$ curl -s http://localhost:8000/reports/bae9a69012
{"id":"bae9a69012","created_at":"2026-12-19T00:03:50+03:00","file":"/reports/bae9a69012/file"}

$ curl -s -o my-report.pdf -w "%{http_code} %{content_type} %{size_download} bytes\n" http://localhost:8000/reports/bae9a69012/file
200 application/pdf 62950 bytes
$ file my-report.pdf
my-report.pdf: PDF document, version 1.4, 4 page(s)
```

## When would this leave the request?

`POST /reports` takes about 1.6 seconds here (one browser launch, 60 rows); I would move the work into a background job with a 202 and a status endpoint as soon as a report takes more than a couple of seconds or several people can press the button at once, because then a request is holding the user hostage and a timeout or a retry would make the work happen twice.

## Ask twice, get one

```text
$ ls reports | wc -l
1
$ curl -s -X POST http://localhost:8000/reports      # double click: click 1
{"id":"bae9a69012","created_at":"2026-12-19T00:03:50+03:00","file":"/reports/bae9a69012/file"}   200
$ curl -s -X POST http://localhost:8000/reports      # click 2
{"id":"bae9a69012","created_at":"2026-12-19T00:03:50+03:00","file":"/reports/bae9a69012/file"}   200
$ ls reports | wc -l
1
$ curl -s -X POST http://localhost:8000/reports -H "Content-Type: application/json" -d '{"force": true}'
{"id":"46fabd7254","created_at":"2026-12-19T00:03:53+03:00","file":"/reports/46fabd7254/file"}   201
$ ls reports | wc -l
2
```

Two POSTs sent at exactly the same moment (both in the background with `&`) also gave one 201 and one 200 with the same id.

The check protects against the double-click and the impatient retry: the same request on the same day returns the report that already exists (200, same id) instead of rendering a second file, and a lock makes two clicks that arrive at the same moment behave the same way. Without such a check a real system pays twice: a billing job that runs twice charges a customer twice, and a "send the monthly statement" job that runs twice emails every customer two copies.

"Today" is the server's local date, the same date printed in the PDF title.

## The page-break trap

The long "Every book" table runs over four A4 pages. [render.py](render.py) has two print rules for it:

```css
tr { break-inside: avoid; }              /* never slice a row across two pages */
thead { display: table-header-group; }   /* repeat the header row on every page */
```

I rendered the report without and with them and checked each page. Without the rules the header row appeared only on page 1, and pages 2 to 4 started straight into the data. With them the header repeats on every page. In my Chromium, no row was actually sliced even without `break-inside: avoid` (every title is whole on one page in both versions). I kept the rule anyway: it costs nothing and protects taller rows.

| Top of page 2, without the rules | Top of page 2, with the rules |
|---|---|
| ![before](docs/page2-top-before.png) | ![after](docs/page2-top-after.png) |

## Page 1 of a generated report

![Page 1 of the generated PDF](docs/report-page-1.png)

## Files

```text
main.py            the API: generate, look up, download; once-per-day check
render.py          HTML template + Playwright PDF printing (python render.py writes reports/test.pdf)
report_data.py     the four aggregation queries
db.py              SQLite connection and schema (books, reports)
seed.py            fills report.db from data/books.json, safe to run twice
check_report.py    prints the report data as JSON
data/books.json    the 60 books from my A9 scraper
docs/              screenshots for this README
```
