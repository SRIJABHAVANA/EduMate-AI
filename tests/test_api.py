def test_health_and_authentication_required(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    response = client.get("/api/documents")
    assert response.status_code == 401


def test_openapi_exposes_learning_routes(client):
    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    assert "/api/tutor/ask" in paths
    assert "/api/tutor/quiz/{attempt_id}/submit" in paths
    assert "/api/documents/{document_id}/file" in paths


def test_local_demo_session_skips_sign_in_but_keeps_api_authentication(client):
    session = client.post("/api/auth/demo-session")
    assert session.status_code == 200
    body = session.json()
    assert body["user"]["email"] == "demo@edumate.ai"

    response = client.get(
        "/api/tutor/progress",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert response.status_code == 200


def test_ai_provider_errors_return_a_clear_gateway_error(client, monkeypatch):
    from google.api_core.exceptions import NotFound

    from app.api.routes import tutor

    session = client.post("/api/auth/demo-session").json()
    headers = {"Authorization": f"Bearer {session['access_token']}"}

    def unavailable_model(_state):
        raise NotFound("The configured model is unavailable")

    monkeypatch.setattr(tutor.tutor_graph, "invoke", unavailable_model)
    response = client.post(
        "/api/tutor/explain",
        headers=headers,
        json={"question": "Explain gravity"},
    )

    assert response.status_code == 502
    assert "Verify the configured model and API key" in response.json()["detail"]


def test_registration_login_and_progress(client):
    email = "student@example.com"
    registration = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "full_name": "Test Student",
            "password": "a-secure-test-password",
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        data={"username": email, "password": "a-secure-test-password"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    response = client.get("/api/tutor/progress", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["total_documents"] == 0
    assert response.json()["total_questions"] == 0


def test_registration_validates_password_length(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "weak@example.com",
            "full_name": "Test Student",
            "password": "short",
        },
    )
    assert response.status_code == 422
