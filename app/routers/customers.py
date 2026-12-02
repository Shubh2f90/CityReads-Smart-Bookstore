"""Customer endpoints. Orders need a customer_id, so this stays small but real."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.deps import get_db
from app.schemas import CustomerCreate, CustomerOut

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate, conn: sqlite3.Connection = Depends(get_db)
) -> CustomerOut:
    try:
        cursor = conn.execute(
            "INSERT INTO customers (name, email) VALUES (?, ?)",
            (payload.name, payload.email),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists",
        ) from exc
    row = conn.execute("SELECT * FROM customers WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return CustomerOut(**dict(row))


@router.get("", response_model=list[CustomerOut])
def list_customers(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[CustomerOut]:
    rows = conn.execute(
        "SELECT * FROM customers ORDER BY id LIMIT ? OFFSET ?", (limit, offset)
    ).fetchall()
    return [CustomerOut(**dict(row)) for row in rows]


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: int, conn: sqlite3.Connection = Depends(get_db)) -> CustomerOut:
    row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    return CustomerOut(**dict(row))
