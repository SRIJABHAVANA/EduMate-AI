from types import SimpleNamespace

from langchain_core.documents import Document

from app.agents import graph as graph_module


class StubModel:
    def __init__(self, *responses):
        self.responses = iter(responses)

    def invoke(self, messages):
        return SimpleNamespace(content=next(self.responses))


def test_document_processing_is_a_langgraph_node(monkeypatch, tmp_path):
    observed = {}

    def fake_processing(**kwargs):
        observed.update(kwargs)
        return 2, {"title": "test.pdf", "page_count": 2}

    monkeypatch.setattr(graph_module, "extract_and_index_pdf", fake_processing)
    result = graph_module.tutor_graph.invoke(
        {
            "task": "process_document",
            "user_id": 12,
            "file_path": str(tmp_path / "test.pdf"),
            "filename": "test.pdf",
            "document_id": 31,
        }
    )

    assert observed["user_id"] == 12
    assert result["page_count"] == 2
    assert result["pdf_metadata"]["title"] == "test.pdf"


def test_rag_answer_returns_citations_and_evaluates_grounding(monkeypatch):
    monkeypatch.setattr(
        graph_module,
        "search_chunks",
        lambda **kwargs: [
            Document(
                page_content="Photosynthesis converts light into chemical energy.",
                metadata={"source": "biology.pdf", "page": 3},
            )
        ],
    )
    model = StubModel("Photosynthesis converts light into chemical energy [biology.pdf, p. 3].", "SUPPORTED")
    monkeypatch.setattr(graph_module, "get_chat_model", lambda: model)

    result = graph_module.tutor_graph.invoke(
        {
            "task": "ask",
            "user_id": 1,
            "prompt": "What does photosynthesis do?",
            "document_ids": [9],
        }
    )

    assert result["grounding"] == "supported"
    assert result["sources"][0]["filename"] == "biology.pdf"
    assert result["sources"][0]["page"] == 3


def test_rag_abstains_when_no_document_chunk_matches(monkeypatch):
    monkeypatch.setattr(graph_module, "search_chunks", lambda **kwargs: [])

    result = graph_module.tutor_graph.invoke(
        {
            "task": "ask",
            "user_id": 1,
            "prompt": "Unanswerable question",
            "document_ids": [9],
        }
    )

    assert result["grounding"] == "not_found"
    assert "couldn't find supporting information" in result["output"]


def test_retrieval_uses_current_question_not_unrelated_chat_history(monkeypatch):
    observed = {}

    def fake_search(**kwargs):
        observed.update(kwargs)
        return []

    monkeypatch.setattr(graph_module, "search_chunks", fake_search)
    graph_module.tutor_graph.invoke(
        {
            "task": "ask",
            "user_id": 1,
            "prompt": "what are newtonrings",
            "document_ids": [9],
            "history": "user: Explain gravity\nassistant: Gravity is an attraction between masses.",
        }
    )

    assert observed["query"] == "what are newtonrings"


def test_evaluator_replaces_an_unsupported_answer(monkeypatch):
    monkeypatch.setattr(
        graph_module,
        "search_chunks",
        lambda **kwargs: [Document(page_content="The source covers photosynthesis.", metadata={"source": "biology.pdf", "page": 2})],
    )
    model = StubModel("The material says gravity is caused by photosynthesis.", "UNSUPPORTED, the answer is unrelated.")
    monkeypatch.setattr(graph_module, "get_chat_model", lambda: model)

    result = graph_module.tutor_graph.invoke(
        {
            "task": "ask",
            "user_id": 1,
            "prompt": "Explain gravity",
            "document_ids": [9],
        }
    )

    assert result["grounding"] == "not_verified"
    assert "couldn't verify a complete answer" in result["output"]


def test_summary_agent_applies_requested_style_to_single_batch(monkeypatch):
    captured = []

    class CapturingModel:
        def invoke(self, messages):
            captured.append(messages[-1].content)
            return SimpleNamespace(content="A concise summary.")

    monkeypatch.setattr(graph_module, "get_chat_model", lambda: CapturingModel())
    graph_module.summary_agent(
        {
            "context": "[Source: biology.pdf, page 1]\nStudy content.",
            "summary_style": "short",
        }
    )

    assert "concise summary in 5-8 bullet points" in captured[0]


def test_general_tutor_route_does_not_query_document_store(monkeypatch):
    monkeypatch.setattr(
        graph_module,
        "search_chunks",
        lambda **kwargs: (_ for _ in ()).throw(AssertionError("general tutor must bypass RAG retrieval")),
    )
    monkeypatch.setattr(graph_module, "get_chat_model", lambda: StubModel("A clear step-by-step explanation."))

    result = graph_module.tutor_graph.invoke(
        {
            "task": "tutor",
            "user_id": 1,
            "prompt": "Explain gravity",
            "document_ids": [],
            "level": "beginner",
            "language": "English",
        }
    )

    assert result["output"] == "A clear step-by-step explanation."
    assert result["grounding"] == "general_knowledge"
