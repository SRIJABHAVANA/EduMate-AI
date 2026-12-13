from pathlib import Path
from types import SimpleNamespace

import requests
from streamlit.testing.v1 import AppTest


def test_quiz_form_does_not_reuse_the_answer_state_key(monkeypatch):
    def fake_request(method, url, **kwargs):
        payload = [{"id": 1, "filename": "biology.pdf", "status": "ready"}] if url.endswith("/api/documents") else []
        return SimpleNamespace(ok=True, status_code=200, json=lambda: payload)

    monkeypatch.setattr(requests, "request", fake_request)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "frontend" / "app.py"))
    app.session_state["token"] = "test-token"
    app.session_state["user"] = {"full_name": "Demo Student", "email": "demo@example.com"}
    app.session_state["study_space"] = "Quiz studio"
    app.session_state["active_quiz"] = {
        "attempt_id": 1,
        "questions": [{"question": "Question?", "options": ["A", "B", "C", "D"]}],
    }
    app.session_state["quiz_answers"] = {}

    app.run(timeout=30)

    assert not app.exception
    assert len(app.form) == 2


def test_quiz_generator_does_not_send_an_empty_topic(monkeypatch):
    requests_made = []

    def fake_request(method, url, **kwargs):
        requests_made.append((method, url))
        payload = [{"id": 1, "filename": "biology.pdf", "status": "ready"}] if url.endswith("/api/documents") else []
        return SimpleNamespace(ok=True, status_code=200, json=lambda: payload)

    monkeypatch.setattr(requests, "request", fake_request)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "frontend" / "app.py"))
    app.session_state["token"] = "test-token"
    app.session_state["user"] = {"full_name": "Demo Student", "email": "demo@example.com"}
    app.session_state["study_space"] = "Quiz studio"

    app.run()
    next(button for button in app.button if button.label == "Generate quiz").click().run()

    assert not app.exception
    assert not any(method == "POST" and url.endswith("/api/tutor/quiz") for method, url in requests_made)
    assert any("at least 2 non-space characters" in warning.value for warning in app.warning)


def test_dashboard_renders_in_both_themes(monkeypatch):
    progress = {
        "total_documents": 2,
        "total_questions": 8,
        "total_quizzes_completed": 1,
        "learning_progress": 75,
        "activity": [{"date": "2025-01-01", "questions": 3}],
        "quiz_results": [{"attempt": "Quiz 1", "score": 80}],
        "recent_documents": [{"filename": "physics.pdf", "status": "ready"}],
        "recent_conversations": [{"content": "Explain Newton's rings"}],
    }
    monkeypatch.setattr(
        requests,
        "request",
        lambda *args, **kwargs: SimpleNamespace(
            ok=True,
            status_code=200,
            json=lambda: progress,
        ),
    )
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "frontend" / "app.py"))
    app.session_state["token"] = "test-token"
    app.session_state["user"] = {"full_name": "Demo Student", "email": "demo@example.com"}
    app.session_state["study_space"] = "Dashboard"

    app.run()
    assert not app.exception
    assert len(app.metric) == 4
    assert app.title[0].value == "Welcome back, Srija"

    app.selectbox[0].select("Dark").run()
    assert not app.exception
    assert len(app.metric) == 4


def test_sidebar_navigation_switches_to_selected_section_page(monkeypatch):
    def fake_request(method, url, **kwargs):
        payload = {} if url.endswith("/api/tutor/progress") else []
        return SimpleNamespace(ok=True, status_code=200, json=lambda: payload)

    monkeypatch.setattr(requests, "request", fake_request)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "frontend" / "app.py"))
    app.session_state["token"] = "test-token"
    app.session_state["user"] = {"full_name": "Demo Student", "email": "demo@example.com"}
    app.session_state["study_space"] = "Dashboard"

    app.run(timeout=30)
    assert not app.exception
    next(button for button in app.button if button.label == "My PDFs").click().run(timeout=30)

    assert not app.exception
    assert app.session_state["study_space"] == "My PDFs"
    assert app.title[0].value == "Study library"


def test_quiz_without_ready_pdfs_offers_a_library_link(monkeypatch):
    requests_made = []

    def fake_request(method, url, **kwargs):
        requests_made.append((method, url))
        return SimpleNamespace(ok=True, status_code=200, json=lambda: [])

    monkeypatch.setattr(requests, "request", fake_request)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "frontend" / "app.py"))
    app.session_state["token"] = "test-token"
    app.session_state["user"] = {"full_name": "Demo Student", "email": "demo@example.com"}
    app.session_state["study_space"] = "Quiz studio"

    app.run()

    assert not app.exception
    assert any(button.label == "Open study library" for button in app.button)
    assert not any(method == "POST" and url.endswith("/api/tutor/quiz") for method, url in requests_made)


def test_quiz_result_remains_visible_after_rerun(monkeypatch):
    def fake_request(method, url, **kwargs):
        payload = [{"id": 1, "filename": "biology.pdf", "status": "ready"}] if url.endswith("/api/documents") else []
        return SimpleNamespace(ok=True, status_code=200, json=lambda: payload)

    monkeypatch.setattr(requests, "request", fake_request)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "frontend" / "app.py"))
    app.session_state["token"] = "test-token"
    app.session_state["user"] = {"full_name": "Demo Student", "email": "demo@example.com"}
    app.session_state["study_space"] = "Quiz studio"
    app.session_state["last_quiz_result"] = {
        "score": 4,
        "total": 5,
        "percentage": 80,
        "review": [{"correct_answer": 0, "explanation": "Plants use light to make sugars."}],
    }

    app.run()
    assert not app.exception
    assert any("Score: 4 / 5 (80%)" in message.value for message in app.success)

    app.run()
    assert not app.exception
    assert any("Score: 4 / 5 (80%)" in message.value for message in app.success)


def test_ui_preview_renders_without_calling_the_api(monkeypatch):
    monkeypatch.setenv("UI_PREVIEW_MODE", "true")

    def reject_api_call(*args, **kwargs):
        raise AssertionError("API must not be called in preview mode")

    monkeypatch.setattr(requests, "request", reject_api_call)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "frontend" / "app.py"))

    app.run(timeout=30)

    assert not app.exception
    assert app.title[0].value == "Welcome back, Srija"
    assert len(app.metric) == 4
    assert any("UI preview only" in message.value for message in app.info)


def test_missing_provider_key_is_explained(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("UI_PREVIEW_MODE", raising=False)
    monkeypatch.setattr(
        requests,
        "request",
        lambda *args, **kwargs: SimpleNamespace(ok=True, status_code=200, json=lambda: {}),
    )
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "frontend" / "app.py"))
    app.session_state["token"] = "test-token"
    app.session_state["user"] = {"full_name": "Srija", "email": "srija@example.com"}
    app.session_state["study_space"] = "Dashboard"

    app.run(timeout=30)

    assert not app.exception
    assert any("GOOGLE_API_KEY" in message.value for message in app.warning)


def test_anonymous_session_sends_the_internal_api_key(monkeypatch):
    observed_headers = []
    monkeypatch.setenv("STREAMLIT_INTERNAL_API_KEY", "private-test-key")
    monkeypatch.delenv("UI_PREVIEW_MODE", raising=False)

    def fake_request(method, url, **kwargs):
        observed_headers.append(kwargs.get("headers", {}))
        payload = (
            {"access_token": "test-token", "user": {"full_name": "Srija", "email": "srija@example.com"}}
            if url.endswith("/api/auth/anonymous-session")
            else {}
        )
        return SimpleNamespace(ok=True, status_code=200, json=lambda: payload)

    monkeypatch.setattr(requests, "request", fake_request)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "frontend" / "app.py"))

    app.run()

    assert not app.exception
    assert observed_headers[0]["X-Streamlit-Internal-Key"] == "private-test-key"
