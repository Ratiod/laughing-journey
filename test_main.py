from fastapi.testclient import TestClient
from main import app

def test_done_matches_between_post_and_get():
    with TestClient(app) as client:
        created = client.post("/todo", json={"title": "buy milk", "done": True}).json()
        fetched = client.get(f"/todo/{created['id']}").json()
        assert created["done"] == fetched["done"] == True

def test_deleting_same_todo_twice_second_is_404():
    with TestClient(app) as client:
        created = client.post("/todo", json={"title": "one-time task"}).json()
        first_delete = client.delete(f"/todo/{created['id']}")
        second_delete = client.delete(f"/todo/{created['id']}")
        assert first_delete.status_code == 204
        assert second_delete.status_code == 404

def test_empty_title_rejected_on_create():
    with TestClient(app) as client:
        response = client.post("/todo", json={"title": ""})
        assert response.status_code == 422

def test_empty_title_rejected_on_update():
    with TestClient(app) as client:
        created = client.post("/todo", json={"title": "valid title"}).json()
        response = client.patch(f"/todo/{created['id']}", json={"title": ""})
        assert response.status_code == 422

def test_create_returns_201():
    with TestClient(app) as client:
        response = client.post("/todo", json={"title": "check status code"})
        assert response.status_code == 201
