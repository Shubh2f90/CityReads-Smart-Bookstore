"""FastAPI application entry point.

Run from the project root:
    .\\.venv\\Scripts\\uvicorn.exe app.main:app --reload
Then open http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import books, customers, orders, reports


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="CityReads Smart Bookstore",
    description=(
        "MVP bookstore backend: books, customers, inventory-safe orders, and SQL reports. "
        "Use this Swagger UI as the demo frontend."
    ),
    version="0.2.0",
    lifespan=lifespan,
)

app.include_router(books.router)
app.include_router(customers.router)
app.include_router(orders.router)
app.include_router(reports.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
