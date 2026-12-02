# Changelog

## 0.2.0
- Added GitHub Actions CI that runs the test suite on every push and pull request.
- Added `POST /orders/{id}/cancel`, which restores stock in one transaction.
- Added `orders.status` with an automatic migration for older databases.
- Sales and best-seller reports now ignore cancelled orders.
- Added `limit` / `offset` pagination to books, customers and orders lists.
- Added customer and migration tests (25+ tests total).

## 0.1.0
- FastAPI + SQLite MVP: books, customers, inventory-safe orders, SQL reports.
