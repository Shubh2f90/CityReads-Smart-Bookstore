"""Order endpoints with transactional stock updates."""

from __future__ import annotations

import sqlite3
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.deps import get_db
from app.schemas import OrderCreate, OrderItemOut, OrderOut

router = APIRouter(prefix="/orders", tags=["orders"])


def _load_order(conn: sqlite3.Connection, order_id: int) -> OrderOut:
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    items = conn.execute(
        "SELECT * FROM order_items WHERE order_id = ? ORDER BY id",
        (order_id,),
    ).fetchall()
    return OrderOut(
        id=order["id"],
        customer_id=order["customer_id"],
        total=order["total"],
        created_at=order["created_at"],
        status=order["status"],
        items=[OrderItemOut(**dict(item)) for item in items],
    )


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(payload: OrderCreate, conn: sqlite3.Connection = Depends(get_db)) -> OrderOut:
    """Create an order and reduce stock in one SQLite transaction.

    sqlite3 starts a transaction on the first write. We commit only after
    every stock check, order insert, and stock update succeeds. If anything
    fails, rollback restores books.stock. The UPDATE also uses
    `stock >= quantity` so stock cannot go negative.
    """
    quantities: dict[int, int] = defaultdict(int)
    for item in payload.items:
        quantities[item.book_id] += item.quantity

    try:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = ?",
            (payload.customer_id,),
        ).fetchone()
        if customer is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

        priced_lines: list[tuple[int, int, float, float]] = []
        order_total = 0.0

        for book_id, quantity in quantities.items():
            book = conn.execute(
                "SELECT id, price, stock FROM books WHERE id = ?",
                (book_id,),
            ).fetchone()
            if book is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Book {book_id} not found",
                )
            if book["stock"] < quantity:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Insufficient stock for book {book_id}: "
                        f"requested {quantity}, available {book['stock']}"
                    ),
                )

            unit_price = float(book["price"])
            line_total = round(unit_price * quantity, 2)
            order_total = round(order_total + line_total, 2)
            priced_lines.append((book_id, quantity, unit_price, line_total))

        cursor = conn.execute(
            "INSERT INTO orders (customer_id, total) VALUES (?, ?)",
            (payload.customer_id, order_total),
        )
        order_id = cursor.lastrowid

        for book_id, quantity, unit_price, line_total in priced_lines:
            conn.execute(
                """
                INSERT INTO order_items (order_id, book_id, quantity, unit_price, line_total)
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_id, book_id, quantity, unit_price, line_total),
            )
            updated = conn.execute(
                """
                UPDATE books
                SET stock = stock - ?
                WHERE id = ? AND stock >= ?
                """,
                (quantity, book_id, quantity),
            )
            if updated.rowcount != 1:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Insufficient stock for book {book_id}",
                )

        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order could not be saved because of a database constraint",
        ) from exc
    except Exception:
        conn.rollback()
        raise

    return _load_order(conn, order_id)


@router.get("", response_model=list[OrderOut])
def list_orders(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[OrderOut]:
    orders = conn.execute(
        "SELECT id FROM orders ORDER BY id LIMIT ? OFFSET ?", (limit, offset)
    ).fetchall()
    return [_load_order(conn, row["id"]) for row in orders]


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, conn: sqlite3.Connection = Depends(get_db)) -> OrderOut:
    return _load_order(conn, order_id)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, conn: sqlite3.Connection = Depends(get_db)) -> OrderOut:
    """Cancel an order and put its books back in stock, in one transaction.

    The order row is kept (status = 'cancelled') so history is not lost.
    Cancelling twice returns 409 so stock can never be restored twice.
    """
    try:
        order = conn.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
        if order["status"] == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Order is already cancelled"
            )

        items = conn.execute(
            "SELECT book_id, quantity FROM order_items WHERE order_id = ?", (order_id,)
        ).fetchall()
        for item in items:
            conn.execute(
                "UPDATE books SET stock = stock + ? WHERE id = ?",
                (item["quantity"], item["book_id"]),
            )
        conn.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return _load_order(conn, order_id)
