def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["app"]


def test_ready(client):
    response = client.get("/api/v1/ready")
    assert response.status_code == 200
    assert "pipeline" in response.json()


def test_index_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Knowledge Chat" in response.text
