# EduMate AI — Interview Preparation

## Explain the project in simple English

EduMate AI helps students study from their own PDF notes. It extracts text from each page, splits it into small passages, converts those passages into numerical vectors, and stores them in a searchable vector database. When a student asks a question, the application searches for relevant passages and asks a configured language model to answer from that evidence. It shows the source PDF and page, and avoids making a PDF-based claim when it cannot find support. Students can also create summaries, quizzes, exam notes, and flashcards, then track their practice in a dashboard.

## 30 technical interview questions and answers

1. **What problem does this project solve?**  
   It makes lengthy course PDFs easier to search and study. It combines source-grounded questions and answers with summaries, quizzes, notes, flashcards, and progress tracking.

2. **Why use RAG?**  
   A language model does not automatically know the contents of a student's private PDFs. RAG retrieves relevant passages at request time and provides them as context, making answers more specific and traceable to those files.

3. **What are the main RAG stages here?**  
   Extract text, preserve page metadata, split into chunks, embed and index chunks, embed/search a question, pass retrieved context to the LLM, evaluate grounding, then return an answer with source metadata.

4. **What are embeddings?**  
   Embeddings are numeric vectors representing semantic features of text. Texts with related meaning are often close in vector space, which enables semantic retrieval beyond exact keyword matches.

5. **How is a question searched?**  
   The same configured Hugging Face embedding model represents the query. Chroma compares it with stored chunk vectors and returns the nearest chunks, optionally filtered to selected document IDs.

6. **Why use ChromaDB?**  
   Chroma offers a straightforward persistent vector store, metadata filters, and a LangChain integration. Its local persistence is convenient for development; production needs a persistent disk or managed vector store.

7. **Why choose Hugging Face embeddings?**  
   Sentence-transformer models are open and can run independently of the generation provider. The model name is environment-configurable, and normalized vectors support cosine-style similarity.

8. **What does chunk overlap do?**  
   Overlap repeats a limited number of characters between adjacent chunks. It helps preserve meaning when a sentence or concept crosses a chunk boundary, at the cost of some repeated index content.

9. **How are page citations preserved?**  
   The PDF is read one page at a time; each page's chunks inherit the filename, one-based page number, and document ID. Retrieved metadata is returned as source citations.

10. **How do you reduce hallucinations?**  
    The answer prompt restricts document Q&A to retrieved context, requires a plain abstention when evidence is missing, asks for inline citations, and routes the generated answer through an evaluation node. This reduces risk but cannot guarantee correctness.

11. **What is the difference between LangChain and LangGraph?**  
    LangChain provides reusable model, prompt, document, and integration abstractions. LangGraph builds stateful workflows from nodes and edges, including conditional routing and shared state.

12. **How does the multi-agent workflow operate?**  
    The graph carries a shared state containing task, question, selected documents, context, sources, output, and grounding status. Conditional routes select retrieval, answer/evaluation, summary, quiz, notes, flashcards, or general tutoring nodes.

13. **What is the evaluation agent responsible for?**  
    It compares the answer to retrieved context and returns a strict supported/unsupported verdict. An unsupported result is replaced with an explicit verification limitation.

14. **Which LLM providers can be configured?**  
    OpenAI, Google Gemini, and an OpenAI-compatible Llama server. Provider keys, model names, and endpoint URLs are read from environment settings.

15. **How can a local Llama model be used?**  
    Run a server that exposes an OpenAI-compatible chat-completions API, then configure the provider as `llama`, set `LLM_BASE_URL` and `LLM_MODEL`, and optionally set `LLM_API_KEY`.

16. **Why use FastAPI?**  
    FastAPI provides Python type-driven request validation, dependency injection, asynchronous upload support, OpenAPI generation, and interactive Swagger UI.

17. **Why use Streamlit?**  
    Streamlit lets the project provide a functional Python dashboard quickly, including file upload, metrics, chat, forms, charts, and interactive study controls.

18. **How is MySQL integrated?**  
    SQLAlchemy models users, document metadata, chat messages, quiz attempts, and flashcards. A `DATABASE_URL` selects MySQL for deployment; SQLite is the local default.

19. **What data is not stored in MySQL?**  
    The original PDF files and Chroma embeddings are stored separately under `STORAGE_DIR`. SQL keeps metadata and references, which avoids storing binary PDFs or vector arrays in relational rows.

20. **How is authentication implemented?**  
    Passwords are hashed using `pwdlib` with its recommended password-hashing configuration. Successful login issues a signed, expiring JWT bearer token; protected routes resolve the current user from the token.

21. **How do you isolate student data?**  
    Route queries constrain records by the authenticated owner's ID. Vector collections are named per user and indexed chunk metadata includes a document ID. Ownership is checked before file or learning-resource operations.

22. **How are quizzes generated and scored?**  
    The model returns JSON containing questions, four options, a zero-based correct option, and an explanation. The server stores answers privately, exposes questions/options, and reveals score/review only after validating submission.

23. **How does follow-up chat work?**  
    Each turn has a conversation ID and is persisted in SQL. Recent turns are loaded for context; they also augment the retrieval query so a short follow-up can be interpreted with the preceding discussion.

24. **How are scanned PDFs supported?**  
    OCR is optional. If enabled and a page has no extractable text, the service uses pdf2image and pytesseract; the host must also install Poppler and Tesseract. Missing dependencies produce an explicit processing failure.

25. **What happens when a PDF fails processing?**  
    The document record remains visible with `failed` status and an error message, while logs include the exception. The student can identify the file that needs correction rather than seeing a false success.

26. **How do you handle long-document summaries?**  
    Selected chunks are loaded in page order, grouped into bounded character batches, summarized individually, and combined into the requested summary style. More advanced token-aware map/reduce is a future improvement.

27. **How is learning progress calculated?**  
    The current dashboard combines average completed-quiz percentage and the proportion of learned flashcards. It also reports counts and a seven-day question-activity chart. It is an engagement indicator, not a formal mastery score.

28. **How would you test the system?**  
    Unit/API tests cover validation, authentication, routes, and database behavior without an LLM. A rights-cleared sample PDF and configured provider are used for separate end-to-end checks of citations, abstention, quiz scoring, persistence, and user isolation.

29. **How is the application deployed?**  
    The FastAPI backend can be deployed from `render.yaml` with a persistent disk for PDFs/Chroma and a configured MySQL URL. Streamlit can run on a separate host with `API_BASE_URL`; CORS and secrets must be configured. A public URL is only reported after smoke tests.

30. **What are the main limitations and next steps?**  
    Synchronous indexing, retrieval quality, model-dependent output, optional OCR system packages, and storage durability are key limitations. Next steps include background jobs, database migrations, retrieval reranking, evaluation datasets, backups, and classroom features.
