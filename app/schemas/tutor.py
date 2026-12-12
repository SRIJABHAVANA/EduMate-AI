from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=4000)
    conversation_id: str | None = None
    document_ids: list[int] | None = None
    level: str = Field(default="intermediate", pattern="^(beginner|intermediate|advanced)$")
    language: str = Field(default="English", max_length=40)


class SourceCitation(BaseModel):
    filename: str
    page: int
    excerpt: str


class AnswerResponse(BaseModel):
    conversation_id: str
    answer: str
    sources: list[SourceCitation]
    grounding: str


class SummaryRequest(BaseModel):
    document_ids: list[int] = Field(min_length=1)
    style: str = Field(default="detailed", pattern="^(short|detailed|chapter|exam)$")


class QuizRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=255)
    document_ids: list[int] | None = None
    count: Literal[5, 10, 20] = 5
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")


class QuizQuestion(BaseModel):
    question: str
    options: list[str] = Field(min_length=4, max_length=4)


class GeneratedQuizQuestion(QuizQuestion):
    correct_answer: int = Field(ge=0, le=3)
    explanation: str


class QuizSubmitRequest(BaseModel):
    answers: list[int] = Field(min_length=1)


class QuizResultResponse(BaseModel):
    score: int
    total: int
    percentage: float
    review: list["QuizReviewQuestion"]


class QuizReviewQuestion(BaseModel):
    question: str
    correct_answer: int
    selected_answer: int | None
    explanation: str


class QuizResponse(BaseModel):
    attempt_id: int
    topic: str
    difficulty: str
    questions: list[QuizQuestion]


class NotesRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=255)
    document_ids: list[int] | None = None


class FlashcardRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=255)
    document_ids: list[int] | None = None
    count: int = Field(default=10, ge=1, le=30)


class FlashcardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question: str
    answer: str
    learned: bool
    difficult: bool


class FlashcardUpdate(BaseModel):
    learned: bool | None = None
    difficult: bool | None = None


class HistoryMessage(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    conversation_id: str
    role: str
    content: str
    created_at: datetime
