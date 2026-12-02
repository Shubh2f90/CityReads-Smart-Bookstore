def _seed_catalog(client):
    customer = client.post(
        "/customers",
        json={"name": "Asha Rao", "email": "asha@example.com"},
    ).json()
    book = client.post(
        "/books",
        json={"title": "Python Crash Course", "author": "Eric Matthes", "price": 20.0, "stock": 5},
    ).json()
    return customer, book


def test_create_order_reduces_stock(client):
    customer, book = _seed_catalog(client)
    response = client.post(
        "/orders",
        json={
            "customer_id": customer["id"],
            "items": [{"book_id": book["id"], "quantity": 2}],
        },
    )
    assert response.status_code == 201
    order = response.json()
    assert order["total"] == 40.0
    assert len(order["items"]) == 1
    assert order["items"][0]["quantity"] == 2

    remaining = client.get(f"/books/{book['id']}").json()
    assert remaining["stock"] == 3


def test_insufficient_stock_does_not_change_inventory(client):
    customer, book = _seed_catalog(client)
    response = client.post(
        "/orders",
        json={
            "customer_id": customer["id"],
            "items": [{"book_id": book["id"], "quantity": 9}],
        },
    )
    assert response.status_code == 409
    assert "Insufficient stock" in response.json()["detail"]

    remaining = client.get(f"/books/{book['id']}").json()
    assert remaining["stock"] == 5

    orders = client.get("/orders")
    assert orders.json() == []


def test_order_missing_customer_or_book(client):
    customer, book = _seed_catalog(client)

    missing_customer = client.post(
        "/orders",
        json={"customer_id": 999, "items": [{"book_id": book["id"], "quantity": 1}]},
    )
    assert missing_customer.status_code == 404

    missing_book = client.post(
        "/orders",
        json={"customer_id": customer["id"], "items": [{"book_id": 999, "quantity": 1}]},
    )
    assert missing_book.status_code == 404

    remaining = client.get(f"/books/{book['id']}").json()
    assert remaining["stock"] == 5


def test_invalid_order_payload(client):
    customer, book = _seed_catalog(client)
    response = client.post(
        "/orders",
        json={"customer_id": customer["id"], "items": [{"book_id": book["id"], "quantity": 0}]},
    )
    assert response.status_code == 422


def test_cannot_delete_book_used_in_order(client):
    customer, book = _seed_catalog(client)
    ordered = client.post(
        "/orders",
        json={
            "customer_id": customer["id"],
            "items": [{"book_id": book["id"], "quantity": 1}],
        },
    )
    assert ordered.status_code == 201
    blocked = client.delete(f"/books/{book['id']}")
    assert blocked.status_code == 409


def test_get_missing_order(client):
    response = client.get("/orders/1")
    assert response.status_code == 404


def _place_order(client, stock=5, quantity=2):
    customer = client.post("/customers", json={"name": "Meera", "email": "meera@example.com"}).json()
    book = client.post(
        "/books", json={"title": "Emma", "author": "Jane Austen", "price": 10, "stock": stock}
    ).json()
    order = client.post(
        "/orders",
        json={"customer_id": customer["id"], "items": [{"book_id": book["id"], "quantity": quantity}]},
    ).json()
    return book, order


def test_cancel_order_restores_stock(client):
    book, order = _place_order(client, stock=5, quantity=2)
    assert client.get(f"/books/{book['id']}").json()["stock"] == 3

    cancelled = client.post(f"/orders/{order['id']}/cancel")

    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert client.get(f"/books/{book['id']}").json()["stock"] == 5


def test_cancel_twice_returns_409_and_does_not_double_restore(client):
    book, order = _place_order(client, stock=5, quantity=2)
    client.post(f"/orders/{order['id']}/cancel")

    again = client.post(f"/orders/{order['id']}/cancel")

    assert again.status_code == 409
    assert client.get(f"/books/{book['id']}").json()["stock"] == 5


def test_cancel_missing_order_returns_404(client):
    assert client.post("/orders/999/cancel").status_code == 404


def test_cancelled_orders_excluded_from_sales_report(client):
    _, order = _place_order(client, stock=5, quantity=2)
    assert client.get("/reports/sales").json()["total_sales"] == 20.0

    client.post(f"/orders/{order['id']}/cancel")

    sales = client.get("/reports/sales").json()
    assert sales["order_count"] == 0
    assert sales["total_sales"] == 0
    assert client.get("/reports/best-sellers").json() == []
