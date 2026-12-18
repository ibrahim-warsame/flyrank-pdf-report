"""Bookstore report API: query -> render -> store -> serve."""
from fastapi import FastAPI

app = FastAPI(title="Bookstore report API")


@app.get("/health")
def health():
    return {"status": "ok"}
