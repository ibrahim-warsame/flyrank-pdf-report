# PDF report generator

FlyRank AI Internship, Backend track, assignment **BE-08 (A8)**. Python lane: FastAPI + SQLite + Playwright.

```bash
pip install -r requirements.txt
playwright install chromium
uvicorn main:app --port 8000
```

## When would this leave the request?

`POST /reports` takes about 1.7 seconds here (one browser launch, 60 rows); I would move the work into a background job with a 202 and a status endpoint as soon as a report takes more than a couple of seconds or several people can press the button at once, because then a request is holding the user hostage and a timeout or a retry would make the work happen twice.
