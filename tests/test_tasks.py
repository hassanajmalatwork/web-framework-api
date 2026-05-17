def _payload(**overrides):
    base = {
        "title": "Write integration tests",
        "description": "Cover the happy paths.",
        "completed": False,
    }
    base.update(overrides)
    return base


def test_create_task_returns_201_and_persists(client):
    response = client.post("/tasks", json=_payload())
    assert response.status_code == 201
    body = response.json()
    assert body["id"] >= 1
    assert body["title"] == "Write integration tests"
    assert body["description"] == "Cover the happy paths."
    assert body["completed"] is False
    assert "created_at" in body


def test_create_task_validation_rejects_empty_title(client):
    response = client.post("/tasks", json=_payload(title=""))
    assert response.status_code == 422


def test_create_task_validation_rejects_oversize_title(client):
    response = client.post("/tasks", json=_payload(title="x" * 300))
    assert response.status_code == 422


def test_list_tasks_returns_newest_first(client):
    a = client.post("/tasks", json=_payload(title="first")).json()
    b = client.post("/tasks", json=_payload(title="second")).json()
    c = client.post("/tasks", json=_payload(title="third")).json()

    response = client.get("/tasks")
    assert response.status_code == 200
    body = response.json()
    assert [t["id"] for t in body] == [c["id"], b["id"], a["id"]]


def test_list_tasks_respects_limit_and_skip(client):
    for i in range(5):
        client.post("/tasks", json=_payload(title=f"t{i}"))

    response = client.get("/tasks", params={"limit": 2})
    assert response.status_code == 200
    assert len(response.json()) == 2

    response = client.get("/tasks", params={"skip": 4, "limit": 2})
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_task_returns_one(client):
    created = client.post("/tasks", json=_payload(title="solo")).json()
    response = client.get(f"/tasks/{created['id']}")
    assert response.status_code == 200
    assert response.json()["title"] == "solo"


def test_get_task_not_found_returns_404(client):
    response = client.get("/tasks/99999")
    assert response.status_code == 404
    assert "99999" in response.json()["detail"]


def test_delete_task_returns_204(client):
    created = client.post("/tasks", json=_payload(title="bye")).json()
    response = client.delete(f"/tasks/{created['id']}")
    assert response.status_code == 204

    follow_up = client.get(f"/tasks/{created['id']}")
    assert follow_up.status_code == 404


def test_delete_unknown_task_returns_404(client):
    response = client.delete("/tasks/42424242")
    assert response.status_code == 404


def test_query_param_validation(client):
    response = client.get("/tasks", params={"skip": -1})
    assert response.status_code == 422
    response = client.get("/tasks", params={"limit": 0})
    assert response.status_code == 422
    response = client.get("/tasks", params={"limit": 9999})
    assert response.status_code == 422
