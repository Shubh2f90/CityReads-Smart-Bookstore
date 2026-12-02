# CityReads Smart Bookstore

![CI](https://github.com/Shubh2f90/CityReads-Smart-Bookstore/actions/workflows/ci.yml/badge.svg)

A small Python backend for a bookstore. It manages books and customers, places inventory-safe orders, and runs SQL reports. There is no custom frontend: the demo UI is FastAPI's built-in Swagger page at `/docs`.

This MVP is meant to be something you can run locally, test, and explain in an interview.

## Project overview

CityReads needs a single API that a clerk could use to:

1. Add and search books, including price and stock.
2. Register customers.
3. Place orders that fail if stock is too low.
4. See sales totals, best sellers, low-stock books, and order summaries.

The database is SQLite. SQL is written by hand so the joins, constraints, and transactions are visible.

## Architecture

```
Browser (Swagger UI /docs)
        |
     FastAPI
        |
  Pydantic schemas   (validate input)
        |
  Router functions   (HTTP <-> SQL)
        |
   sqlite3 + bookstore.db
```

| Piece | Role |
| --- | --- |
| `app/main.py` | Creates the FastAPI app, loads routers, creates tables on startup |
| `app/config.py` | Reads `DATABASE_PATH` from the environment |
| `app/database.py` | Opens SQLite, turns on foreign keys, defines the schema |
| `app/schemas.py` | Request/response models (Pydantic) |
| `app/deps.py` | One database connection per HTTP request |
| `app/routers/` | Endpoints for books, customers, orders, reports |
| `tests/` | Pytest coverage for success, validation, missing rows, and stock |

What this project deliberately does **not** include: login, payments, a React/HTML frontend, background workers, or an ORM.

## Setup (Windows)

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If the virtual environment already exists, skip `python -m venv .venv` and only activate + install.

Optional: copy `.env.example` to `.env`. The app currently reads `DATABASE_PATH` from the process environment. It never hardcodes passwords or API keys because it does not need any.

## Run the API

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

Then open:

- Swagger UI: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

Tables are created automatically in `data/bookstore.db` the first time the app starts.

## API examples

Create a book:

```powershell
curl -X POST http://127.0.0.1:8000/books -H "Content-Type: application/json" -d "{\"title\":\"Dune\",\"author\":\"Frank Herbert\",\"isbn\":\"9780441172719\",\"price\":14.99,\"stock\":8}"
```

Search books:

```powershell
curl "http://127.0.0.1:8000/books?q=dune"
```

Create a customer, then an order:

```powershell
curl -X POST http://127.0.0.1:8000/customers -H "Content-Type: application/json" -d "{\"name\":\"Asha Rao\",\"email\":\"asha@example.com\"}"

curl -X POST http://127.0.0.1:8000/orders -H "Content-Type: application/json" -d "{\"customer_id\":1,\"items\":[{\"book_id\":1,\"quantity\":2}]}"
```

Reports:

```powershell
curl http://127.0.0.1:8000/reports/sales
curl http://127.0.0.1:8000/reports/best-sellers
curl "http://127.0.0.1:8000/reports/low-stock?threshold=5"
curl http://127.0.0.1:8000/reports/orders
```

Useful routes:

| Method | Path | What it does |
| --- | --- | --- |
| POST | `/books` | Create a book |
| GET | `/books` | List or search (`?q=`), paginated with `?limit=&offset=` |
| GET | `/books/{id}` | Book details |
| PUT | `/books/{id}` | Partial update |
| DELETE | `/books/{id}` | Delete (blocked if the book is on an order) |
| POST | `/customers` | Create a customer |
| GET | `/customers` | List customers |
| POST | `/orders` | Place an order and reduce stock |
| POST | `/orders/{id}/cancel` | Cancel an order and restore stock (409 if already cancelled) |
| GET | `/orders/{id}` | Order with line items |
| GET | `/reports/sales` | Order count and total sales |
| GET | `/reports/best-sellers` | Books ranked by copies sold |
| GET | `/reports/low-stock` | Books at or below a stock threshold |
| GET | `/reports/orders` | One row per order with customer and totals |

## Database design

```
customers 1───< orders 1───< order_items >───1 books
```

- **books**: `id`, `title`, `author`, unique `isbn`, `price >= 0`, `stock >= 0`
- **customers**: `id`, `name`, unique `email`
- **orders**: `id`, `customer_id` (FK), `total >= 0`, `created_at`, `status` (`placed` or `cancelled`)
- **order_items**: `id`, `order_id` (FK), `book_id` (FK), `quantity > 0`, `unit_price`, `line_total`

Indexes exist on book title/author, `order_items.book_id`, and `orders.customer_id` because search and reports filter/join those columns.

**How an order stays consistent**

1. Validate the JSON (quantity must be > 0).
2. Confirm the customer exists.
3. For each book, read current price and stock.
4. Reject the whole order if any book is missing or stock is too low.
5. Insert `orders` and `order_items`.
6. `UPDATE books SET stock = stock - ? WHERE id = ? AND stock >= ?`
7. Commit. Any error rolls back so stock and orders stay in sync.

The `CHECK (stock >= 0)` constraint is a last line of defense. The application still checks stock first so the API can return a clear 409 error.

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Tests use a temporary SQLite file, not `data/bookstore.db`. They cover:

- Successful create/list/update/delete
- Invalid bodies (422 from Pydantic)
- Missing book/customer/order (404)
- Duplicate ISBN/email (409)
- Insufficient stock (409) without creating an order or changing stock
- Reports after a real order
- Refusing to delete a book that already appears on an order
- Order cancellation: stock restored once, second cancel rejected, reports ignore cancelled orders
- Pagination limits and the `orders.status` database migration

## Limitations

- Single local SQLite file; not tuned for many concurrent writers.
- Prices are stored as floating-point numbers. A production system would usually store integer cents.
- No authentication, so anyone who can reach the API can change data.
- No payments, shipping, tax, discounts, or returns.
- Library loans mentioned in the original idea are not in this MVP.
- Email checks are basic (`@` and a dot in the domain), not a full RFC parser.

## Roadmap

- [x] Inventory-safe orders, SQL reports, tests, CI
- [x] Pagination and order cancellation
- [ ] Store prices as integer cents
- [ ] Library loans (borrow/return with due dates)
- [ ] Authentication for clerk endpoints
- [ ] Docker image and deployment

## Interview talking points

- **Why FastAPI?** Automatic docs, type hints, and Pydantic validation with little boilerplate.
- **Why sqlite3 instead of an ORM?** The SQL (JOINs, CHECK, transactions) is the skill this project is meant to show.
- **Why a transaction on checkout?** Stock and the order must change together or not at all.
- **Why 409 for stock?** The request is syntactically valid, but it conflicts with current inventory.
- **How does cancellation stay safe?** Stock is restored and the status flips inside one transaction, and a second cancel returns 409, so stock is never restored twice.
- **Why keep cancelled orders?** Deleting rows loses history; a status column keeps an audit trail and reports simply filter on it.
