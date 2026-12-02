def test_create_and_get_book(client):
    response = client.post(
        "/books",
        json={
            "title": "The Alchemist",
            "author": "Paulo Coelho",
            "isbn": "9780061122415",
            "price": 12.99,
            "stock": 10,
        },
    )
    assert response.status_code == 201
    book = response.json()
    assert book["id"] == 1
    assert book["title"] == "The Alchemist"
    assert book["stock"] == 10

    fetched = client.get(f"/books/{book['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["author"] == "Paulo Coelho"


def test_list_and_search_books(client):
    client.post("/books", json={"title": "Dune", "author": "Frank Herbert", "price": 15, "stock": 3})
    client.post("/books", json={"title": "Emma", "author": "Jane Austen", "price": 8, "stock": 2})

    all_books = client.get("/books")
    assert all_books.status_code == 200
    assert len(all_books.json()) == 2

    search = client.get("/books", params={"q": "austen"})
    assert search.status_code == 200
    titles = [book["title"] for book in search.json()]
    assert titles == ["Emma"]


def test_update_book(client):
    created = client.post(
        "/books",
        json={"title": "Old Title", "author": "Author", "price": 5, "stock": 1},
    ).json()
    response = client.put(f"/books/{created['id']}", json={"title": "New Title", "stock": 4})
    assert response.status_code == 200
    assert response.json()["title"] == "New Title"
    assert response.json()["stock"] == 4
    assert response.json()["price"] == 5


def test_delete_book(client):
    created = client.post(
        "/books",
        json={"title": "Disposable", "author": "Author", "price": 1, "stock": 1},
    ).json()
    deleted = client.delete(f"/books/{created['id']}")
    assert deleted.status_code == 204
    missing = client.get(f"/books/{created['id']}")
    assert missing.status_code == 404


def test_invalid_book_payload(client):
    response = client.post(
        "/books",
        json={"title": "  ", "author": "Author", "price": -1, "stock": -3},
    )
    assert response.status_code == 422


def test_missing_book(client):
    response = client.get("/books/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Book not found"


def test_duplicate_isbn(client):
    payload = {
        "title": "Book A",
        "author": "Author",
        "isbn": "111",
        "price": 9,
        "stock": 1,
    }
    assert client.post("/books", json=payload).status_code == 201
    conflict = client.post("/books", json={**payload, "title": "Book B"})
    assert conflict.status_code == 409


def test_book_list_pagination(client):
    for i in range(5):
        client.post("/books", json={"title": f"Book {i}", "author": "A", "price": 5, "stock": 1})

    first = client.get("/books", params={"limit": 2, "offset": 0}).json()
    second = client.get("/books", params={"limit": 2, "offset": 2}).json()

    assert [b["title"] for b in first] == ["Book 0", "Book 1"]
    assert [b["title"] for b in second] == ["Book 2", "Book 3"]


def test_book_list_rejects_bad_limit(client):
    assert client.get("/books", params={"limit": 0}).status_code == 422
