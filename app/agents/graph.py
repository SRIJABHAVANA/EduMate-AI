import json
import re
from pathlib import Path
from typing import Any, Literal, TypedDict

from langchain_core.documents import Document as LCDocument
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

from app.services.llm import get_chat_model
from app.services.documents import extract_and_index_pdf
from app.services.vector_store import load_document_chunks, search_chunks


class TutorState(TypedDict, total=False):
    task: Literal["process_document", "ask", "summary", "quiz", "notes", "flashcards", "tutor"]
    user_id: int
    prompt: str
    file_path: str
    filename: str
    document_id: int
    page_count: int
    pdf_metadata: dict[str, Any]
    document_ids: list[int] | None
    level: str
    language: str
    history: str
    summary_style: str
    quiz_count: int
    difficulty: str
    context: str
    sources: list[dict[str, Any]]
    output: str
    grounding: str


def _content(message: Any) -> str:
    content = message.content
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        return "\n".join(
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in content
        ).strip()
    return str(content).strip()


def retrieval_agent(state: TutorState) -> dict[str, Any]:
    if state["task"] == "summary" and state.get("document_ids"):
        matches = load_document_chunks(state["user_id"], state["document_ids"])
    else:
        matches = search_chunks(
            user_id=state["user_id"],
            query=state["prompt"],
            document_ids=state.get("document_ids"),
        )
    sources: list[dict[str, Any]] = []
    context_parts: list[str] = []
    for document in matches:
        filename = str(document.metadata.get("source", "Uploaded document"))
        page = int(document.metadata.get("page", 1))
        excerpt = document.page_content.strip()
        sources.append({"filename": filename, "page": page, "excerpt": excerpt[:500]})
        context_parts.append(f"[Source: {filename}, page {page}]\n{excerpt}")
    return {"context": "\n\n---\n\n".join(context_parts), "sources": sources}


def document_processing_agent(state: TutorState) -> dict[str, Any]:
    page_count, metadata = extract_and_index_pdf(
        path=Path(state["file_path"]),
        filename=state["filename"],
        user_id=state["user_id"],
        document_id=state["document_id"],
    )
    return {"page_count": page_count, "pdf_metadata": metadata, "grounding": "processed"}


def answer_generation_agent(state: TutorState) -> dict[str, str]:
    context = state.get("context", "")
    if not context:
        return {
            "output": "I couldn't find supporting information in the selected uploaded documents. Try selecting a processed PDF or rephrasing the question.",
            "grounding": "not_found",
        }
    response = get_chat_model().invoke(
        [
            SystemMessage(
                content=(
                    "You are EduMate, a careful educational tutor. Answer only from the supplied "
                    "document context. Do not add facts from memory. If the context does not answer "
                    "the question, say so plainly. Cite evidence inline using [filename, p. N]. "
                    "Explain at the requested level and language."
                )
            ),
            HumanMessage(
                content=(
                    f"Student level: {state.get('level', 'intermediate')}\n"
                    f"Answer language: {state.get('language', 'English')}\n"
                    f"Recent conversation:\n{state.get('history', '')}\n"
                    f"Question: {state['prompt']}\n\nDocument context:\n{context}"
                )
            ),
        ]
    )
    return {"output": _content(response), "grounding": "pending"}


def evaluation_agent(state: TutorState) -> dict[str, str]:
    if not state.get("context"):
        return {"grounding": "not_found"}
    response = get_chat_model().invoke(
        [
            SystemMessage(
                content=(
                    "You are a strict factuality evaluator. Compare the answer only to the provided "
                    "context. Return exactly SUPPORTED if every factual claim is supported, otherwise "
                    "return exactly UNSUPPORTED."
                )
            ),
            HumanMessage(
                content=f"Context:\n{state['context']}\n\nAnswer:\n{state['output']}",
            ),
        ]
    )
    verdict_match = re.match(r"^(SUPPORTED|UNSUPPORTED)\b", _content(response), re.IGNORECASE)
    if verdict_match is None:
        raise RuntimeError("The answer-evaluation agent returned an invalid verdict")
    verdict = verdict_match.group(1).upper()
    if verdict == "SUPPORTED":
        return {"grounding": "supported"}
    return {
        "grounding": "not_verified",
        "output": (
            "I couldn't verify a complete answer from the selected documents. "
            "Please consult the cited pages or ask a narrower question."
        ),
    }


def summary_agent(state: TutorState) -> dict[str, str]:
    if not state.get("context"):
        raise ValueError("No readable content was retrieved from the selected document(s)")
    style = state.get("summary_style", "detailed")
    style_instructions = {
        "short": "Write a concise summary in 5-8 bullet points.",
        "detailed": "Write a structured summary with headings, main topics, important concepts, key definitions, formulas, and takeaways.",
        "chapter": "Organize the summary by chapter or section when headings are present.",
        "exam": "Create exam-oriented notes with main topics, key concepts, definitions, and formulas.",
    }
    context_sections = state["context"].split("\n\n---\n\n")
    batches: list[str] = []
    current: list[str] = []
    current_length = 0
    for section in context_sections:
        if current and current_length + len(section) > 10_000:
            batches.append("\n\n---\n\n".join(current))
            current, current_length = [], 0
        current.append(section)
        current_length += len(section)
    if current:
        batches.append("\n\n---\n\n".join(current))

    model = get_chat_model()
    partial_summaries = []
    for index, batch in enumerate(batches, start=1):
        instruction = (
            style_instructions[style]
            if len(batches) == 1
            else f"Part {index} of {len(batches)}. Extract its key ideas."
        )
        response = model.invoke(
            [
                SystemMessage(content="Summarize only the supplied study material. Do not invent details."),
                HumanMessage(content=f"{instruction}\n\nStudy material:\n{batch}"),
            ]
        )
        partial_summaries.append(_content(response))
    if len(partial_summaries) == 1:
        output = partial_summaries[0]
    else:
        response = model.invoke(
            [
                SystemMessage(content="Combine study-material summaries without adding unsupported information."),
                HumanMessage(
                    content=(
                        f"{style_instructions[style]}\n\n"
                        f"Partial summaries:\n{chr(10).join(partial_summaries)}"
                    )
                ),
            ]
        )
        output = _content(response)
    return {"output": output, "grounding": "document_context"}


def quiz_generation_agent(state: TutorState) -> dict[str, str]:
    if not state.get("context"):
        raise ValueError("No readable content was retrieved for this quiz")
    count = state.get("quiz_count", 5)
    prompt = (
        f"Create exactly {count} multiple-choice questions about {state['prompt']!r} "
        f"at {state.get('difficulty', 'medium')} difficulty. Use only the study context. "
        "Return a JSON object with a 'questions' array. Each question must have 'question', "
        "'options' (exactly four strings), 'correct_answer' (zero-based integer 0-3), and "
        "'explanation'. Return JSON only, without markdown.\n\n"
        f"Study context:\n{state['context']}"
    )
    response = get_chat_model().invoke(
        [SystemMessage(content="You create accurate educational assessments grounded in source material."),
         HumanMessage(content=prompt)]
    )
    return {"output": _extract_json(_content(response)), "grounding": "document_context"}


def notes_agent(state: TutorState) -> dict[str, str]:
    if not state.get("context"):
        raise ValueError("No readable content was retrieved for these notes")
    response = get_chat_model().invoke(
        [
            SystemMessage(content="Create accurate study notes only from the supplied material."),
            HumanMessage(
                content=(
                    f"Create short notes on {state['prompt']}. Include important definitions, "
                    "2-mark, 5-mark, and 10-mark practice questions, and formulas if relevant. "
                    f"Do not fabricate information.\n\nMaterial:\n{state['context']}"
                )
            ),
        ]
    )
    return {"output": _content(response), "grounding": "document_context"}


def flashcard_generation_agent(state: TutorState) -> dict[str, str]:
    if not state.get("context"):
        raise ValueError("No readable content was retrieved for these flashcards")
    count = state.get("quiz_count", 10)
    response = get_chat_model().invoke(
        [
            SystemMessage(
                content=(
                    "Create concise educational question-and-answer flashcards. "
                    "Use only supplied material and return valid JSON only."
                )
            ),
            HumanMessage(
                content=(
                    f"Create exactly {count} flashcards about {state['prompt']}. "
                    "Return an object with a 'flashcards' array, each item containing "
                    "'question' and 'answer' strings. Do not use markdown.\n\n"
                    f"Study context:\n{state['context']}"
                )
            ),
        ]
    )
    return {"output": _extract_json(_content(response)), "grounding": "document_context"}


def general_tutor_agent(state: TutorState) -> dict[str, str]:
    response = get_chat_model().invoke(
        [
            SystemMessage(
                content=(
                    "You are EduMate, a friendly educational tutor. Explain step by step, use a "
                    "practical example, and adapt to the requested level and language. Distinguish "
                    "well-established facts from uncertainty."
                )
            ),
            HumanMessage(
                content=(
                    f"Level: {state.get('level', 'intermediate')}\n"
                    f"Language: {state.get('language', 'English')}\n"
                    f"Recent conversation:\n{state.get('history', '')}\n"
                    f"Student question: {state['prompt']}"
                )
            ),
        ]
    )
    return {"output": _content(response), "grounding": "general_knowledge"}


def _extract_json(value: str) -> str:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", value.strip(), flags=re.IGNORECASE)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end < start:
        raise ValueError("The quiz agent did not return a JSON object")
    payload = cleaned[start : end + 1]
    json.loads(payload)
    return payload


def _route_task(state: TutorState) -> str:
    return {
        "ask": "answer",
        "summary": "summary",
        "quiz": "quiz",
        "notes": "notes",
        "flashcards": "flashcards",
        "tutor": "tutor",
    }[state["task"]]


def _route_start(state: TutorState) -> str:
    if state["task"] == "process_document":
        return "process"
    return "tutor" if state["task"] == "tutor" else "retrieve"


def _route_after_answer(state: TutorState) -> str:
    return "evaluate" if state.get("grounding") == "pending" else "done"


def build_tutor_graph():
    graph = StateGraph(TutorState)
    graph.add_node("document_processing_agent", document_processing_agent)
    graph.add_node("retrieval_agent", retrieval_agent)
    graph.add_node("answer_generation_agent", answer_generation_agent)
    graph.add_node("evaluation_agent", evaluation_agent)
    graph.add_node("summarization_agent", summary_agent)
    graph.add_node("quiz_generation_agent", quiz_generation_agent)
    graph.add_node("notes_agent", notes_agent)
    graph.add_node("flashcard_generation_agent", flashcard_generation_agent)
    graph.add_node("general_tutor_agent", general_tutor_agent)
    graph.add_conditional_edges(
        START,
        _route_start,
        {
            "process": "document_processing_agent",
            "retrieve": "retrieval_agent",
            "tutor": "general_tutor_agent",
        },
    )
    graph.add_edge("document_processing_agent", END)
    graph.add_conditional_edges(
        "retrieval_agent",
        _route_task,
        {
            "answer": "answer_generation_agent",
            "summary": "summarization_agent",
            "quiz": "quiz_generation_agent",
            "notes": "notes_agent",
            "flashcards": "flashcard_generation_agent",
            "tutor": "general_tutor_agent",
        },
    )
    graph.add_conditional_edges(
        "answer_generation_agent",
        _route_after_answer,
        {"evaluate": "evaluation_agent", "done": END},
    )
    graph.add_edge("evaluation_agent", END)
    graph.add_edge("summarization_agent", END)
    graph.add_edge("quiz_generation_agent", END)
    graph.add_edge("notes_agent", END)
    graph.add_edge("flashcard_generation_agent", END)
    graph.add_edge("general_tutor_agent", END)
    return graph.compile()


tutor_graph = build_tutor_graph()
