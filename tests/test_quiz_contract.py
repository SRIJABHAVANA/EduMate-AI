import pytest
from pydantic import ValidationError

from app.agents.graph import _extract_json
from app.schemas.tutor import QuizRequest


def test_quiz_contract_only_accepts_supported_question_counts():
    assert QuizRequest(topic="cells", count=5).count == 5
    with pytest.raises(ValidationError):
        QuizRequest(topic="cells", count=7)


def test_quiz_json_parser_accepts_fenced_json_and_rejects_non_json():
    payload = '{"questions": []}'
    assert _extract_json(f"```json\n{payload}\n```") == payload
    with pytest.raises(ValueError, match="JSON object"):
        _extract_json("No structured quiz was returned")
