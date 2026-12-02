def test_create_and_get_customer(client):
    created = client.post("/customers", json={"name": "Asha Rao", "email": "asha@example.com"})
    assert created.status_code == 201

    fetched = client.get(f"/customers/{created.json()['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["email"] == "asha@example.com"


def test_duplicate_email_returns_409(client):
    body = {"name": "Asha Rao", "email": "asha@example.com"}
    client.post("/customers", json=body)
    again = client.post("/customers", json=body)
    assert again.status_code == 409


def test_missing_customer_returns_404(client):
    assert client.get("/customers/999").status_code == 404


def test_invalid_email_returns_422(client):
    response = client.post("/customers", json={"name": "No Email", "email": "not-an-email"})
    assert response.status_code == 422
