def test_reports_after_orders(client):
    customer = client.post(
        "/customers",
        json={"name": "Dev Kumar", "email": "dev@example.com"},
    ).json()
    dune = client.post(
        "/books",
        json={"title": "Dune", "author": "Frank Herbert", "price": 10, "stock": 10},
    ).json()
    emma = client.post(
        "/books",
        json={"title": "Emma", "author": "Jane Austen", "price": 8, "stock": 2},
    ).json()

    client.post(
        "/orders",
        json={
            "customer_id": customer["id"],
            "items": [
                {"book_id": dune["id"], "quantity": 3},
                {"book_id": emma["id"], "quantity": 1},
            ],
        },
    )

    sales = client.get("/reports/sales")
    assert sales.status_code == 200
    assert sales.json()["order_count"] == 1
    assert sales.json()["total_sales"] == 38.0

    best = client.get("/reports/best-sellers")
    assert best.status_code == 200
    assert best.json()[0]["title"] == "Dune"
    assert best.json()[0]["copies_sold"] == 3

    low = client.get("/reports/low-stock", params={"threshold": 2})
    assert low.status_code == 200
    titles = [row["title"] for row in low.json()]
    assert "Emma" in titles
    assert "Dune" not in titles

    summaries = client.get("/reports/orders")
    assert summaries.status_code == 200
    assert summaries.json()[0]["customer_name"] == "Dev Kumar"
    assert summaries.json()[0]["item_count"] == 2
    assert summaries.json()[0]["total"] == 38.0


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
