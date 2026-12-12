"""End-to-end smoke test of the Smart Library API."""
import os
# remove any stale file DB so seeding runs fresh
if os.path.exists("library.db"):
    os.remove("library.db")

from fastapi.testclient import TestClient
from app.main import app
from app.db.init_db import init_db

init_db()
client = TestClient(app)


def test_flow():
    # login as student
    r = client.post("/api/v1/auth/login", json={"email": "rahul@student.in", "password": "password123"})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    # root
    assert client.get("/").status_code == 200
    assert client.get("/health").json()["status"] == "ok"

    # smart search
    r = client.get("/api/v1/books/smart-search", params={"q": "artificial intelligence machine learning"})
    assert r.status_code == 200, r.text
    results = r.json()
    assert len(results) > 0
    print("Smart search top hit:", results[0]["title"], "score", results[0]["score"])

    # get a book id
    r = client.get("/api/v1/books", params={"q": "machine learning"})
    assert r.status_code == 200
    book_id = r.json()[0]["id"]

    # issue
    r = client.post("/api/v1/issues", json={"book_id": book_id}, headers=h)
    assert r.status_code == 201, r.text
    issue_id = r.json()["id"]
    assert r.json()["status"] == "active"

    # cannot issue same copy again (only 3 copies, issue 3 total should be fine, 4th ok too since different copy)
    # return
    r = client.post(f"/api/v1/issues/{issue_id}/return", headers=h)
    assert r.status_code == 200, r.text

    # recommendations (cold start -> top rated)
    r = client.get("/api/v1/smart/recommendations", headers=h)
    assert r.status_code == 200, r.text
    print("Recommendations:", [b["title"] for b in r.json()])

    # notifications
    r = client.get("/api/v1/notifications", headers=h)
    assert r.status_code == 200
    assert len(r.json()) >= 2  # issue + return notifications

    # librarian overview
    r = client.post("/api/v1/auth/login", json={"email": "librarian@library.in", "password": "password123"})
    lib_token = r.json()["access_token"]
    lh = {"Authorization": f"Bearer {lib_token}"}
    r = client.get("/api/v1/smart/reports/overview", headers=lh)
    assert r.status_code == 200, r.text
    print("Overview:", r.json())

    # popular books
    r = client.get("/api/v1/smart/reports/popular-books", headers=lh)
    assert r.status_code == 200

    # review
    r = client.post(f"/api/v1/books/{book_id}/reviews", json={"rating": 5, "comment": "Great!"}, headers=h)
    assert r.status_code == 201, r.text

    print("\nAll smoke tests passed.")


if __name__ == "__main__":
    test_flow()
