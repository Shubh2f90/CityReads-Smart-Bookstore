"""Pydantic models: request bodies and response shapes.

Pydantic runs before your route function. Invalid JSON never reaches the database.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, field_validator


class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=200)
    isbn: Optional[str] = Field(default=None, max_length=32)
    price: float = Field(ge=0)
    stock: int = Field(ge=0, default=0)

    @field_validator("title", "author")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be blank")
        return cleaned

    @field_validator("isbn")
    @classmethod
    def strip_isbn(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class BookUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    author: Optional[str] = Field(default=None, min_length=1, max_length=200)
    isbn: Optional[str] = Field(default=None, max_length=32)
    price: Optional[float] = Field(default=None, ge=0)
    stock: Optional[int] = Field(default=None, ge=0)

    @field_validator("title", "author")
    @classmethod
    def strip_optional_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be blank")
        return cleaned


class BookOut(BaseModel):
    id: int
    title: str
    author: str
    isbn: Optional[str] = None
    price: float
    stock: int


class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=254)

    @field_validator("name", "email")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be blank")
        return cleaned

    @field_validator("email")
    @classmethod
    def basic_email(cls, value: str) -> str:
        # Keep this simple (no extra email-validator dependency).
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("must look like an email address")
        return value.lower()


class CustomerOut(BaseModel):
    id: int
    name: str
    email: str


class OrderItemIn(BaseModel):
    book_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    customer_id: int = Field(gt=0)
    items: list[OrderItemIn] = Field(min_length=1)


class OrderItemOut(BaseModel):
    id: int
    book_id: int
    quantity: int
    unit_price: float
    line_total: float


class OrderOut(BaseModel):
    id: int
    customer_id: int
    total: float
    created_at: str
    status: str
    items: list[OrderItemOut]


class SalesReport(BaseModel):
    order_count: int
    total_sales: float


class BestSellerRow(BaseModel):
    book_id: int
    title: str
    author: str
    copies_sold: int
    revenue: float


class LowStockRow(BaseModel):
    id: int
    title: str
    author: str
    stock: int


class OrderSummaryRow(BaseModel):
    order_id: int
    customer_name: str
    customer_email: str
    item_count: int
    total: float
    created_at: str
