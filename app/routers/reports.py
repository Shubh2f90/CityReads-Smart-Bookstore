"""Read-only SQL reports for sales and inventory."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Query

from app.deps import get_db
from app.schemas import BestSellerRow, LowStockRow, OrderSummaryRow, SalesReport

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/sales", response_model=SalesReport)
def total_sales(conn: sqlite3.Connection = Depends(get_db)) -> SalesReport:
    row = conn.execute(
        """
        SELECT COUNT(*) AS order_count,
               COALESCE(SUM(total), 0) AS total_sales
        FROM orders
        WHERE status = 'placed'
        """
    ).fetchone()
    return SalesReport(order_count=row["order_count"], total_sales=row["total_sales"])


@router.get("/best-sellers", response_model=list[BestSellerRow])
def best_sellers(
    limit: int = Query(default=5, ge=1, le=50),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[BestSellerRow]:
    rows = conn.execute(
        """
        SELECT b.id AS book_id,
               b.title,
               b.author,
               COALESCE(SUM(oi.quantity), 0) AS copies_sold,
               COALESCE(SUM(oi.line_total), 0) AS revenue
        FROM books b
        JOIN order_items oi ON oi.book_id = b.id
        JOIN orders o ON o.id = oi.order_id AND o.status = 'placed'
        GROUP BY b.id, b.title, b.author
        ORDER BY copies_sold DESC, revenue DESC, b.id
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [BestSellerRow(**dict(row)) for row in rows]


@router.get("/low-stock", response_model=list[LowStockRow])
def low_stock(
    threshold: int = Query(default=5, ge=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[LowStockRow]:
    rows = conn.execute(
        """
        SELECT id, title, author, stock
        FROM books
        WHERE stock <= ?
        ORDER BY stock ASC, id
        """,
        (threshold,),
    ).fetchall()
    return [LowStockRow(**dict(row)) for row in rows]


@router.get("/orders", response_model=list[OrderSummaryRow])
def order_summaries(conn: sqlite3.Connection = Depends(get_db)) -> list[OrderSummaryRow]:
    rows = conn.execute(
        """
        SELECT o.id AS order_id,
               c.name AS customer_name,
               c.email AS customer_email,
               COUNT(oi.id) AS item_count,
               o.total,
               o.created_at
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        LEFT JOIN order_items oi ON oi.order_id = o.id
        GROUP BY o.id, c.name, c.email, o.total, o.created_at
        ORDER BY o.id
        """
    ).fetchall()
    return [OrderSummaryRow(**dict(row)) for row in rows]
