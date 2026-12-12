# Demo Video Script and Storyboard

**Suggested length:** 5–7 minutes  
**Preparation:** Start API and Streamlit, configure the LLM provider, and use a short rights-cleared sample PDF. Hide API keys and private data from the recording.

| Time | Screen / action | Narration |
|---|---|---|
| 0:00–0:25 | Title slide and dashboard | “EduMate AI is a multi-agent study assistant. It makes a student's own PDFs searchable and turns them into cited answers and practice material.” |
| 0:25–0:55 | Architecture diagram | “The Streamlit app calls a FastAPI backend. SQL stores users and learning activity; PDFs and Chroma embeddings live in persistent file storage. LangGraph routes study tasks to dedicated nodes.” |
| 0:55–1:35 | Register/sign in, open My PDFs | “Students authenticate before accessing their own data. I will upload a sample PDF and show the page-aware processing status.” Upload and wait for status `ready`; show filename and page count. |
| 1:35–2:20 | Ask my PDFs | “The question is embedded and matched against the selected PDF chunks. The answer is grounded in retrieved passages and includes a source page.” Ask a question whose answer appears in the sample; open the cited page in the PDF if possible. |
| 2:20–2:45 | Ask unsupported question | “When the selected material does not contain evidence, the tutor says that rather than pretending the PDF supports an answer.” Ask an unrelated question and show the abstention. |
| 2:45–3:20 | General tutor | “General tutoring is separate from document RAG. The student can choose beginner, intermediate, or advanced explanations and request Telugu or English.” Ask for a short step-by-step explanation. |
| 3:20–4:20 | Quiz studio | “A quiz can contain 5, 10, or 20 questions at three difficulty levels. The correct options stay server-side until submission.” Generate a five-question quiz, submit, show score and explanations. |
| 4:20–5:05 | Notes and flashcards | “The app generates exam-style notes and revision cards. Cards can be flipped and marked learned or difficult.” Generate a small card set and update one status. |
| 5:05–5:35 | Dashboard and Swagger | “The dashboard reports uploaded documents, questions, completed quizzes, activity, and revision progress. FastAPI also provides typed OpenAPI documentation.” Show metrics and `/docs`. |
| 5:35–6:00 | Close | “EduMate combines retrieval, citations, agent routing, and study tracking. Deployment is verified separately; a live URL should only be included after the complete external smoke test.” |

## Recording checklist

- Confirm API `/health` and UI are responding before recording.
- Use a demo account and non-sensitive documents.
- Check the model provider key privately; never show `.env` or provider dashboard.
- Keep the sample PDF short enough for responsive ingestion.
- Capture citations, the abstention path, quiz feedback, and persistent flashcard state.
- If a model or network call fails, fix the setup and re-record; do not edit the video to imply a call succeeded when it did not.
