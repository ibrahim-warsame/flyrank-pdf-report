# PDF report generator

FlyRank AI Internship, Backend track, assignment **BE-08 (A8)**. Python lane: FastAPI + SQLite + Playwright.

```bash
pip install -r requirements.txt
playwright install chromium
uvicorn main:app --port 8000
```

## When would this leave the request?

`POST /reports` takes about 1.7 seconds here (one browser launch, 60 rows); I would move the work into a background job with a 202 and a status endpoint as soon as a report takes more than a couple of seconds or several people can press the button at once, because then a request is holding the user hostage and a timeout or a retry would make the work happen twice.

## Ask twice, get one

The check protects against the double-click and the impatient retry: the same request on the same day returns the report that already exists (200, same id) instead of rendering a second file, and a lock makes two clicks that arrive at the same moment behave the same way. Without such a check a real system pays twice: a billing job that runs twice charges a customer twice, and a "send the monthly statement" job that runs twice emails every customer two copies.
