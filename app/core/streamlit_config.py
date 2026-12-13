import os
from collections.abc import Mapping, MutableMapping


_PROVIDER_SETTINGS = (
    "LLM_PROVIDER",
    "LLM_MODEL",
    "OPENAI_API_KEY",
    "GOOGLE_API_KEY",
    "LLM_BASE_URL",
    "LLM_API_KEY",
)


def apply_provider_secrets(
    secrets: Mapping[str, object],
    environ: MutableMapping[str, str] | None = None,
) -> None:
    target = os.environ if environ is None else environ
    for name in _PROVIDER_SETTINGS:
        value = secrets.get(name)
        if value is not None and str(value).strip() and not target.get(name):
            target[name] = str(value).strip()
