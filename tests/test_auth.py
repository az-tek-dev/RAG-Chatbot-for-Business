def test_knowledge_bases_require_api_key(client):
    response = client.get("/api/v1/knowledge-bases")
    assert response.status_code == 401


def test_knowledge_bases_reject_invalid_key(client):
    response = client.get(
        "/api/v1/knowledge-bases",
        headers={"X-API-Key": "wrong-key", "X-Tenant-Id": "demo"},
    )
    assert response.status_code == 401


def test_list_knowledge_bases_with_valid_key(client, auth_headers):
    response = client.get("/api/v1/knowledge-bases", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []
