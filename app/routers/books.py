"""Book CRUD and search endpoints."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.deps import get_db
from app.schemas import BookCreate, BookOut, BookUpdate

router = APIRouter(prefix="/books", tags=["books"])


def _book_or_404(conn: sqlite3.Connection, book_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")
    return row


@router.post("", response_model=BookOut, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookCreate, conn: sqlite3.Connection = Depends(get_db)) -> BookOut:
    try:
        cursor = conn.execute(
            """
            INSERT INTO books (title, author, isbn, price, stock)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payload.title, payload.author, payload.isbn, payload.price, payload.stock),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A book with this ISBN already exists",
        ) from exc
    row = _book_or_404(conn, cursor.lastrowid)
    return BookOut(**dict(row))


@router.get("", response_model=list[BookOut])
def list_books(
    q: str | None = Query(default=None, description="Search title, author, or ISBN"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[BookOut]:
    if q:
        like = f"%{q.strip()}%"
        rows = conn.execute(
            """
            SELECT * FROM books
            WHERE title LIKE ? OR author LIKE ? OR IFNULL(isbn, '') LIKE ?
            ORDER BY id
            LIMIT ? OFFSET ?
            """,
            (like, like, like, limit, offset),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM books ORDER BY id LIMIT ? OFFSET ?", (limit, offset)
        ).fetchall()
    return [BookOut(**dict(row)) for row in rows]


@router.get("/{book_id}", response_model=BookOut)
def get_book(book_id: int, conn: sqlite3.Connection = Depends(get_db)) -> BookOut:
    return BookOut(**dict(_book_or_404(conn, book_id)))


@router.put("/{book_id}", response_model=BookOut)
def update_book(
    book_id: int,
    payload: BookUpdate,
    conn: sqlite3.Connection = Depends(get_db),
) -> BookOut:
    current = dict(_book_or_404(conn, book_id))
    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    current.update(data)
    try:
        conn.execute(
            """
            UPDATE books
            SET title = ?, author = ?, isbn = ?, price = ?, stock = ?
            WHERE id = ?
            """,
            (
                current["title"],
                current["author"],
                current.get("isbn"),
                current["price"],
                current["stock"],
                book_id,
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A book with this ISBN already exists",
        ) from exc
    return BookOut(**dict(_book_or_404(conn, book_id)))


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int, conn: sqlite3.Connection = Depends(get_db)) -> None:
    _book_or_404(conn, book_id)
    try:
        conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a book that appears on existing orders",
        ) from exc
