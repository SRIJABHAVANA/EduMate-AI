def test_health_and_authentication_required(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    response = client.get("/api/documents")
    assert response.status_code == 401


def test_groq_is_supported_as_an_openai_compatible_provider():
    from app.core.config import Settings

    settings = Settings(
        llm_provider="groq",
        llm_model="openai/gpt-oss-20b",
        llm_base_url="https://api.groq.com/openai/v1",
        llm_api_key="test-key",
    )

    assert settings.llm_provider == "groq"


def test_openapi_exposes_learning_routes(client):
    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    paths = schema.json()["paths"]
    assert "/api/tutor/ask" in paths
    assert "/api/tutor/quiz/{attempt_id}/submit" in paths
    assert "/api/documents/{document_id}/file" in paths


def test_api_can_be_mounted_under_streamlit_prefix():
    from app.main import create_api_app
    from fastapi.testclient import TestClient
    from starlette.applications import Starlette
    from starlette.routing import Mount

    mounted_app = Starlette(routes=[Mount("/api", app=create_api_app(api_prefix=""))])
    with TestClient(mounted_app) as mounted_client:
        response = mounted_client.get("/api/health")
        duplicate_prefix = mounted_client.get("/api/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert duplicate_prefix.status_code == 404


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


def test_anonymous_sessions_get_separate_user_data(client):
    first = client.post("/api/auth/anonymous-session")
    second = client.post("/api/auth/anonymous-session")

    assert first.status_code == 200
    assert second.status_code == 200
    first_session = first.json()
    second_session = second.json()
    assert first_session["user"]["email"] != second_session["user"]["email"]

    first_progress = client.get(
        "/api/tutor/progress",
        headers={"Authorization": f"Bearer {first_session['access_token']}"},
    )
    second_progress = client.get(
        "/api/tutor/progress",
        headers={"Authorization": f"Bearer {second_session['access_token']}"},
    )
    assert first_progress.status_code == 200
    assert second_progress.status_code == 200
    assert first_progress.json()["total_documents"] == 0
    assert second_progress.json()["total_documents"] == 0


def test_streamlit_internal_key_allows_anonymous_session_in_production(client, monkeypatch):
    from types import SimpleNamespace

    from app.api.routes import auth

    internal_key = "private-streamlit-test-key"
    monkeypatch.setenv("STREAMLIT_INTERNAL_API_KEY", internal_key)
    monkeypatch.setattr(
        auth,
        "get_settings",
        lambda: SimpleNamespace(demo_login_enabled=True, environment="production"),
    )

    denied = client.post("/api/auth/anonymous-session")
    accepted = client.post(
        "/api/auth/anonymous-session",
        headers={"X-Streamlit-Internal-Key": internal_key},
    )

    assert denied.status_code == 404
    assert accepted.status_code == 200
    assert accepted.json()["user"]["full_name"] == "Srija"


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


def test_ai_provider_quota_errors_return_an_actionable_rate_limit(client, monkeypatch):
    from google.api_core.exceptions import ResourceExhausted

    from app.api.routes import tutor

    session = client.post("/api/auth/demo-session").json()
    headers = {"Authorization": f"Bearer {session['access_token']}"}

    def quota_exceeded(_state):
        raise ResourceExhausted("You exceeded your current quota")

    monkeypatch.setattr(tutor.tutor_graph, "invoke", quota_exceeded)
    response = client.post(
        "/api/tutor/explain",
        headers=headers,
        json={"question": "Explain gravity"},
    )

    assert response.status_code == 429
    assert "Google AI quota exceeded" in response.json()["detail"]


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
