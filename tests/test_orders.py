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
