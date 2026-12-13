from app.core.streamlit_config import apply_provider_secrets


def test_apply_provider_secrets_loads_groq_settings_without_overriding_environment():
    environ = {"LLM_MODEL": "environment-model"}

    apply_provider_secrets(
        {
            "LLM_PROVIDER": " groq ",
            "LLM_MODEL": "secret-model",
            "LLM_BASE_URL": " https://api.groq.com/openai/v1 ",
            "LLM_API_KEY": " secret-key ",
            "GOOGLE_API_KEY": "",
        },
        environ,
    )

    assert environ == {
        "LLM_PROVIDER": "groq",
        "LLM_MODEL": "environment-model",
        "LLM_BASE_URL": "https://api.groq.com/openai/v1",
        "LLM_API_KEY": "secret-key",
    }
