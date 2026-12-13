import json
import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from google.api_core.exceptions import GoogleAPICallError, ResourceExhausted
from openai import OpenAIError

from app.agents.graph import tutor_graph
from app.api.deps import get_current_user
from app.db.models import ChatMessage, Document, Flashcard, QuizAttempt, User
from app.db.session import get_db
from app.schemas.tutor import (
    AnswerResponse,
    AskRequest,
    FlashcardRequest,
    FlashcardResponse,
    FlashcardUpdate,
    GeneratedQuizQuestion,
    HistoryMessage,
    NotesRequest,
    QuizQuestion,
    QuizRequest,
    QuizResponse,
    QuizResultResponse,
    QuizReviewQuestion,
    QuizSubmitRequest,
    SummaryRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/tutor", tags=["learning"])


def _select_documents(db: Session, user_id: int, requested: list[int] | None) -> list[int]:
    query = db.query(Document).filter(Document.owner_id == user_id, Document.status == "ready")
    if requested:
        ids = list(dict.fromkeys(requested))
        documents = query.filter(Document.id.in_(ids)).all()
        if len(documents) != len(ids):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or more selected documents are not ready or do not exist")
        return ids
    return [document.id for document in query.all()]


def _history_context(db: Session, user_id: int, conversation_id: str | None) -> tuple[str, str]:
    conversation_id = conversation_id or str(uuid4())
    if not conversation_id:
        return conversation_id, ""
    messages = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.owner_id == user_id,
            ChatMessage.conversation_id == conversation_id,
        )
        .order_by(ChatMessage.created_at.desc())
        .limit(8)
        .all()
    )
    messages.reverse()
    history = "\n".join(f"{message.role}: {message.content}" for message in messages)
    return conversation_id, history


def _run_graph(**state):
    try:
        return tutor_graph.invoke(state)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ResourceExhausted as exc:
        logger.warning("The configured AI provider quota was exceeded")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Google AI quota exceeded. Check your Google AI Studio quota and billing, then retry.",
        ) from exc
    except (GoogleAPICallError, OpenAIError) as exc:
        logger.exception("The configured AI provider failed to handle a tutor request")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI provider could not complete the request. Verify the configured model and API key, then retry.",
        ) from exc


@router.post("/ask", response_model=AnswerResponse)
def ask_question(
    payload: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document_ids = _select_documents(db, current_user.id, payload.document_ids)
    if not document_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload and process a PDF before asking document questions")
    conversation_id, history = _history_context(db, current_user.id, payload.conversation_id)
    result = _run_graph(
        task="ask",
        user_id=current_user.id,
        prompt=payload.question,
        document_ids=document_ids,
        level=payload.level,
        language=payload.language,
        history=history,
    )
    db.add_all(
        [
            ChatMessage(owner_id=current_user.id, conversation_id=conversation_id, role="user", content=payload.question),
            ChatMessage(
                owner_id=current_user.id,
                conversation_id=conversation_id,
                role="assistant",
                content=result["output"],
                sources_json=json.dumps(result.get("sources", [])),
            ),
        ]
    )
    db.commit()
    return AnswerResponse(
        conversation_id=conversation_id,
        answer=result["output"],
        sources=result.get("sources", []),
        grounding=result.get("grounding", "unknown"),
    )


@router.post("/explain")
def explain_topic(
    payload: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation_id, history = _history_context(db, current_user.id, payload.conversation_id)
    result = _run_graph(
        task="tutor",
        user_id=current_user.id,
        prompt=payload.question,
        document_ids=[],
        level=payload.level,
        language=payload.language,
        history=history,
    )
    db.add_all(
        [
            ChatMessage(owner_id=current_user.id, conversation_id=conversation_id, role="user", content=payload.question),
            ChatMessage(owner_id=current_user.id, conversation_id=conversation_id, role="assistant", content=result["output"]),
        ]
    )
    db.commit()
    return {"conversation_id": conversation_id, "answer": result["output"]}


@router.post("/summary")
def summarize_documents(
    payload: SummaryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document_ids = _select_documents(db, current_user.id, payload.document_ids)
    result = _run_graph(
        task="summary",
        user_id=current_user.id,
        prompt="Summarize the selected study documents",
        document_ids=document_ids,
        summary_style=payload.style,
    )
    return {"summary": result["output"], "sources": result.get("sources", [])}


@router.post("/quiz", response_model=QuizResponse)
def generate_quiz(
    payload: QuizRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document_ids = _select_documents(db, current_user.id, payload.document_ids)
    if not document_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload a processed PDF before generating a quiz")
    result = _run_graph(
        task="quiz",
        user_id=current_user.id,
        prompt=payload.topic,
        document_ids=document_ids,
        quiz_count=payload.count,
        difficulty=payload.difficulty,
    )
    try:
        raw_questions = json.loads(result["output"])["questions"]
        questions = [GeneratedQuizQuestion.model_validate(item) for item in raw_questions]
        if len(questions) != payload.count:
            raise ValueError(f"Expected {payload.count} questions, received {len(questions)}")
    except (KeyError, TypeError, json.JSONDecodeError, ValueError) as exc:
        logger.exception("Quiz generation returned invalid question data")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The quiz model returned invalid question data; please retry") from exc

    attempt = QuizAttempt(
        owner_id=current_user.id,
        topic=payload.topic,
        difficulty=payload.difficulty,
        question_count=len(questions),
        quiz_data=json.dumps([question.model_dump() for question in questions]),
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return QuizResponse(
        attempt_id=attempt.id,
        topic=attempt.topic,
        difficulty=attempt.difficulty,
        questions=[QuizQuestion(question=q.question, options=q.options) for q in questions],
    )


@router.post("/quiz/{attempt_id}/submit", response_model=QuizResultResponse)
def submit_quiz(
    attempt_id: int,
    payload: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    attempt = db.query(QuizAttempt).filter(
        QuizAttempt.id == attempt_id,
        QuizAttempt.owner_id == current_user.id,
    ).first()
    if attempt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz attempt not found")
    if attempt.completed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This quiz has already been submitted")
    questions = [GeneratedQuizQuestion.model_validate(item) for item in json.loads(attempt.quiz_data)]
    if len(payload.answers) != len(questions) or any(answer not in range(4) for answer in payload.answers):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Submit one option index (0-3) for every quiz question")
    score = sum(answer == question.correct_answer for answer, question in zip(payload.answers, questions))
    attempt.score = score / len(questions) * 100
    attempt.completed = True
    db.commit()
    review = [
        QuizReviewQuestion(
            question=question.question,
            correct_answer=question.correct_answer,
            selected_answer=selected,
            explanation=question.explanation,
        )
        for question, selected in zip(questions, payload.answers)
    ]
    return QuizResultResponse(score=score, total=len(questions), percentage=attempt.score, review=review)


@router.post("/notes")
def generate_notes(
    payload: NotesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document_ids = _select_documents(db, current_user.id, payload.document_ids)
    if not document_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload a processed PDF before generating notes")
    result = _run_graph(
        task="notes",
        user_id=current_user.id,
        prompt=payload.topic,
        document_ids=document_ids,
    )
    return {"notes": result["output"], "sources": result.get("sources", [])}


@router.post("/flashcards", response_model=list[FlashcardResponse], status_code=status.HTTP_201_CREATED)
def generate_flashcards(
    payload: FlashcardRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document_ids = _select_documents(db, current_user.id, payload.document_ids)
    if not document_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload a processed PDF before generating flashcards")
    result = _run_graph(
        task="flashcards",
        user_id=current_user.id,
        prompt=payload.topic,
        document_ids=document_ids,
        quiz_count=payload.count,
    )
    try:
        raw = json.loads(result["output"])["flashcards"]
        if len(raw) != payload.count:
            raise ValueError(f"Expected {payload.count} cards, received {len(raw)}")
        cards = [
            Flashcard(owner_id=current_user.id, question=item["question"], answer=item["answer"])
            for item in raw
        ]
    except (KeyError, TypeError, json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Could not create flashcards from model output") from exc
    db.add_all(cards)
    db.commit()
    for card in cards:
        db.refresh(card)
    return cards


@router.get("/flashcards", response_model=list[FlashcardResponse])
def list_flashcards(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(Flashcard).filter(Flashcard.owner_id == current_user.id).order_by(Flashcard.created_at.desc()).all()


@router.patch("/flashcards/{flashcard_id}", response_model=FlashcardResponse)
def update_flashcard(
    flashcard_id: int,
    payload: FlashcardUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    card = db.query(Flashcard).filter(
        Flashcard.id == flashcard_id,
        Flashcard.owner_id == current_user.id,
    ).first()
    if card is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flashcard not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(card, field, value)
    db.commit()
    db.refresh(card)
    return card


@router.get("/history", response_model=list[HistoryMessage])
def get_history(
    conversation_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(ChatMessage).filter(ChatMessage.owner_id == current_user.id)
    if conversation_id:
        query = query.filter(ChatMessage.conversation_id == conversation_id)
    return query.order_by(ChatMessage.created_at.desc()).limit(100).all()


@router.get("/progress")
def get_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    documents = db.query(Document).filter(Document.owner_id == current_user.id).order_by(Document.created_at.desc()).limit(5).all()
    messages = db.query(ChatMessage).filter(
        ChatMessage.owner_id == current_user.id,
        ChatMessage.role == "user",
    ).order_by(ChatMessage.created_at.desc()).limit(8).all()
    recent_quizzes = db.query(QuizAttempt).filter(
        QuizAttempt.owner_id == current_user.id,
        QuizAttempt.completed.is_(True),
    ).order_by(QuizAttempt.created_at.desc()).limit(10).all()
    completed_quizzes = db.query(QuizAttempt).filter(
        QuizAttempt.owner_id == current_user.id,
        QuizAttempt.completed.is_(True),
    ).all()
    total_documents = db.query(Document).filter(Document.owner_id == current_user.id).count()
    total_questions = db.query(ChatMessage).filter(
        ChatMessage.owner_id == current_user.id,
        ChatMessage.role == "user",
    ).count()
    total_quizzes = db.query(QuizAttempt).filter(
        QuizAttempt.owner_id == current_user.id,
        QuizAttempt.completed.is_(True),
    ).count()
    total_cards = db.query(Flashcard).filter(Flashcard.owner_id == current_user.id).count()
    learned_cards = db.query(Flashcard).filter(
        Flashcard.owner_id == current_user.id,
        Flashcard.learned.is_(True),
    ).count()
    quiz_accuracy = (
        sum(quiz.score for quiz in completed_quizzes) / len(completed_quizzes)
        if completed_quizzes
        else 0
    )
    card_progress = learned_cards / total_cards * 100 if total_cards else 0
    progress = round((quiz_accuracy + card_progress) / 2) if total_quizzes or total_cards else 0
    activity = {}
    from datetime import date, timedelta

    for days_ago in range(6, -1, -1):
        day = date.today() - timedelta(days=days_ago)
        activity[day.isoformat()] = 0
    for message in db.query(ChatMessage).filter(
        ChatMessage.owner_id == current_user.id,
        ChatMessage.role == "user",
    ).all():
        day = message.created_at.date().isoformat()
        if day in activity:
            activity[day] += 1
    return {
        "total_documents": total_documents,
        "total_questions": total_questions,
        "total_quizzes_completed": total_quizzes,
        "learning_progress": progress,
        "learned_flashcards": learned_cards,
        "total_flashcards": total_cards,
        "activity": [{"date": day, "questions": count} for day, count in activity.items()],
        "recent_documents": documents,
        "recent_conversations": messages,
        "quiz_results": [
            {"attempt": f"{quiz.topic} · {quiz.created_at.date().isoformat()}", "score": quiz.score}
            for quiz in reversed(recent_quizzes)
        ],
    }
