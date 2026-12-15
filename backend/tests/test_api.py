from fastapi.testclient import TestClient

from backend.main import create_app


def client(mode="offline"):
    return TestClient(create_app(mode=mode))


def test_health_and_session_creation():
    with client() as test_client:
        health = test_client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["mode"] == "offline"
        session = test_client.post("/api/sessions").json()
        assert session["session_id"] and session["label"] == "Synthetic offline demo"


def test_offline_chat_and_synthetic_catalog():
    with client() as test_client:
        session_id = test_client.post("/api/sessions").json()["session_id"]
        response = test_client.post(f"/api/sessions/{session_id}/chat", json={"message": "Show Sample Matte"})
        assert response.status_code == 200
        assert response.json()["mode"] == "offline"
        assert "synthetic" in response.json()["text"].lower()
        products = test_client.get("/api/products?q=Matte").json()
        assert products["status"] == "ok" and products["synthetic"]
        assert products["products"][0]["source_id"].startswith("synthetic-catalog")


def test_room_selection_estimate_and_pdf():
    with client() as test_client:
        session_id = test_client.post("/api/sessions").json()["session_id"]
        product = test_client.get("/api/products?q=Matte").json()["products"][0]
        selected = test_client.post(f"/api/sessions/{session_id}/products/select",
                                    json={"product_id": product["product_id"]})
        assert selected.status_code == 200
        room = test_client.post(f"/api/sessions/{session_id}/rooms", json={
            "name": "Living room", "length": 4, "width": 3, "height": 2.5,
            "windows": 2, "doors": 1, "coats": 2,
        })
        assert room.status_code == 200 and room.json()["room"]["area"] == 30
        estimate = test_client.get(f"/api/sessions/{session_id}/estimate")
        assert estimate.status_code == 200
        assert estimate.json()["litres"] == 6
        assert estimate.json()["container_count"] == 3
        assert estimate.json()["total_cost"] == 60
        pdf = test_client.get(f"/api/sessions/{session_id}/report.pdf")
        assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
        assert pdf.content.startswith(b"%PDF")


def test_invalid_room_and_isolated_sessions():
    with client() as test_client:
        first = test_client.post("/api/sessions").json()["session_id"]
        second = test_client.post("/api/sessions").json()["session_id"]
        bad = test_client.post(f"/api/sessions/{first}/rooms", json={
            "name": "bad", "length": -1, "width": 3, "height": 2.5,
            "windows": 0, "doors": 0, "coats": 1,
        })
        assert bad.status_code == 422
        assert test_client.get(f"/api/sessions/{first}/state").json()["rooms"] == []
        assert test_client.get(f"/api/sessions/{second}/state").json()["rooms"] == []


def test_not_found_and_delete():
    with client() as test_client:
        assert test_client.get("/api/sessions/missing/state").status_code == 404
        session_id = test_client.post("/api/sessions").json()["session_id"]
        assert test_client.delete(f"/api/sessions/{session_id}").json()["deleted"]
        assert test_client.get(f"/api/sessions/{session_id}/state").status_code == 404
