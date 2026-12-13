import base64
import os

import requests
import streamlit as st
import pandas as pd
from streamlit.errors import StreamlitSecretNotFoundError


try:
    API_BASE_URL = os.getenv("API_BASE_URL") or st.secrets.get(
        "API_BASE_URL", "http://localhost:8000"
    )
except StreamlitSecretNotFoundError:
    API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

API_BASE_URL = API_BASE_URL.rstrip("/")


st.set_page_config(page_title="EduMate AI", page_icon="📚", layout="wide")


def is_preview_mode():
    value = os.getenv("UI_PREVIEW_MODE")
    if value is None:
        try:
            value = st.secrets.get("UI_PREVIEW_MODE")
        except StreamlitSecretNotFoundError:
            value = None
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def missing_provider_setting():
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    setting_name = {
        "gemini": "GOOGLE_API_KEY",
        "openai": "OPENAI_API_KEY",
        "llama": "LLM_BASE_URL",
        "groq": "LLM_API_KEY",
    }.get(provider)
    if setting_name is None:
        return None
    value = os.getenv(setting_name)
    if value is None:
        try:
            value = st.secrets.get(setting_name)
        except StreamlitSecretNotFoundError:
            value = None
    return setting_name if not str(value or "").strip() else None


def api_call(method, path, *, authenticated=True, **kwargs):
    headers = kwargs.pop("headers", {})
    if authenticated and st.session_state.get("token"):
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    if path == "/api/auth/anonymous-session":
        internal_api_key = os.getenv("STREAMLIT_INTERNAL_API_KEY")
        if internal_api_key:
            headers["X-Streamlit-Internal-Key"] = internal_api_key
    try:
        response = requests.request(
            method,
            f"{API_BASE_URL}{path}",
            headers=headers,
            timeout=180,
            **kwargs,
        )
    except requests.RequestException as exc:
        st.error(f"Cannot reach the EduMate API at {API_BASE_URL}: {exc}")
        return None
    if not response.ok:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        st.error(f"API error ({response.status_code}): {detail}")
        return None
    if response.status_code == 204:
        return {}
    try:
        return response.json()
    except ValueError:
        return response.text


def download_call(path):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    try:
        response = requests.get(f"{API_BASE_URL}{path}", headers=headers, timeout=60)
    except requests.RequestException as exc:
        st.error(f"Cannot reach the EduMate API: {exc}")
        return None
    if not response.ok:
        st.error(f"Could not download PDF ({response.status_code}): {response.text}")
        return None
    return response.content


def style(theme):
    appearance = (
        ("linear-gradient(140deg, #1d2850, #263d65)", "#40527b", "#dbeafe", "#17213a", "#526894")
        if theme == "Dark"
        else ("linear-gradient(140deg, #ede9fe, #dbeafe)", "#c4b5fd", "#4f46e5", "#ffffff", "#b8b2f6")
    )
    colors = (
        (
            "#151d31",
            "#312e81",
            "#0f766e",
            "#edf2ff",
            "#bfdbfe",
            "#a5b4fc",
            "rgba(190, 205, 235, .2)",
            "#4f46e5",
            "#27344d",
            "0 8px 22px rgba(0, 0, 0, .18)",
        )
        if theme == "Dark"
        else (
            "#f7f9ff",
            "#3730a3",
            "#0f766e",
            "#1c2541",
            "#eef2ff",
            "#4f46e5",
            "#dfe5f2",
            "#4f46e5",
            "#edf0ff",
            "0 8px 22px rgba(38, 48, 92, .08)",
        )
    )
    st.html(
        f"""
        <style>
        .st-key-dashboard-hero {{
          background: linear-gradient(118deg, {colors[1]} 0%, #4f46e5 48%, {colors[2]} 100%);
          border: 1px solid {colors[6]}; border-radius: 22px;
          box-shadow: {colors[9]}; padding: 1.3rem 1.6rem; margin-bottom: 1.1rem;
          font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
        }}
        .st-key-dashboard-hero h1 {{
          color: #ffffff; font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
          font-size: 2.05rem; font-weight: 720; letter-spacing: -0.035em; line-height: 1.15;
          margin-bottom: .35rem;
        }}
        .st-key-dashboard-hero p {{
          color: #e0e7ff; font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
          font-size: 1rem; margin-bottom: 0;
        }}
        .st-key-dashboard-metric-documents,
        .st-key-dashboard-metric-questions,
        .st-key-dashboard-metric-quizzes,
        .st-key-dashboard-metric-progress {{
          background: {colors[0]}; border: 1px solid {colors[6]};
          border-radius: 16px; padding: .55rem .65rem;
          box-shadow: {colors[9]}; font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
        }}
        .st-key-dashboard-metric-documents {{ border-top: 3px solid #4f46e5; }}
        .st-key-dashboard-metric-questions {{ border-top: 3px solid #0891b2; }}
        .st-key-dashboard-metric-quizzes {{ border-top: 3px solid #d97706; }}
        .st-key-dashboard-metric-progress {{ border-top: 3px solid #059669; }}
        .st-key-dashboard-activity-card,
        .st-key-dashboard-quiz-card,
        .st-key-dashboard-pdfs-card,
        .st-key-dashboard-conversations-card {{
          background: {colors[0]}; border: 1px solid {colors[6]};
          border-radius: 18px; padding: .75rem .9rem; box-shadow: {colors[9]};
          font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
        }}
        .st-key-dashboard-activity-card,
        .st-key-dashboard-quiz-card,
        .st-key-dashboard-pdfs-card,
        .st-key-dashboard-conversations-card {{ margin-bottom: 1rem; }}
        .st-key-dashboard-activity-card h3,
        .st-key-dashboard-quiz-card h3,
        .st-key-dashboard-pdfs-card h3,
        .st-key-dashboard-conversations-card h3 {{
          color: {colors[3]}; font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
          font-size: 1.15rem; font-weight: 680; letter-spacing: -.015em;
        }}
        .st-key-dashboard-add-pdfs button,
        .st-key-dashboard-ask-pdfs button {{
          min-height: 3rem; border-radius: 12px; font-weight: 650;
          font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
          transition: transform 140ms ease, box-shadow 140ms ease;
        }}
        .st-key-dashboard-add-pdfs button {{
          background: {colors[7]}; border-color: {colors[7]}; color: #ffffff;
          box-shadow: 0 5px 14px rgba(79, 70, 229, .24);
        }}
        .st-key-dashboard-add-pdfs button:hover {{
          background: #4338ca; border-color: #4338ca;
          box-shadow: 0 8px 18px rgba(79, 70, 229, .3); transform: translateY(-1px);
        }}
        .st-key-dashboard-ask-pdfs button {{
          background: {colors[8]}; border-color: {colors[6]}; color: {colors[3]};
        }}
        .st-key-dashboard-ask-pdfs button:hover {{
          border-color: {colors[5]}; transform: translateY(-1px);
        }}
        .st-key-sidebar-brand {{
          background: linear-gradient(145deg, {colors[1]}, {colors[7]} 58%, {colors[2]});
          border: 1px solid {colors[6]}; border-radius: 18px;
          box-shadow: {colors[9]}; padding: .8rem 1rem; margin-bottom: .85rem;
          font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
        }}
        .st-key-sidebar-brand h3 {{
          color: #ffffff; font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
          font-size: 1.2rem; font-weight: 720; letter-spacing: -.025em;
          margin-bottom: .2rem;
        }}
        .st-key-sidebar-brand p {{
          color: #e0e7ff; font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
          font-size: .82rem; margin-bottom: .25rem;
        }}
        .st-key-sidebar-brand a,
        .st-key-sidebar-brand strong {{
          color: #ffffff; font-weight: 650; text-decoration: none;
        }}
        .st-key-sidebar-appearance,
        .st-key-sidebar-navigation {{
          background: linear-gradient(155deg, {colors[0]}, {colors[8]});
          border: 1px solid {colors[6]};
          border-radius: 16px; box-shadow: {colors[9]};
          padding: .55rem .65rem; margin-bottom: .8rem;
          font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
        }}
        .st-key-sidebar-appearance p,
        .st-key-sidebar-navigation p {{
          color: {colors[3]}; font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
        }}
        .st-key-sidebar-appearance {{
          background: {appearance[0]}; border-color: {appearance[1]};
        }}
        .st-key-sidebar-appearance p {{
          color: {appearance[2]}; font-size: .76rem; font-weight: 750;
          letter-spacing: .1em;
        }}
        .st-key-sidebar-appearance [role="combobox"] {{
          background: {appearance[3]}; border-color: {appearance[4]};
          border-radius: 12px;
        }}
        .st-key-sidebar-appearance [role="combobox"]:hover {{
          border-color: {appearance[2]};
        }}
        .st-key-sidebar-navigation h4 {{
          color: {colors[3]}; font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
          font-size: .76rem; font-weight: 750; letter-spacing: .1em;
          margin: .15rem 0 .65rem; text-transform: uppercase;
        }}
        .st-key-sidebar-navigation button {{
          border-radius: 11px; font-family: "Segoe UI", "Aptos", system-ui, sans-serif;
          font-size: .94rem; font-weight: 600; min-height: 2.65rem;
          text-align: left; transition: transform 140ms ease, box-shadow 140ms ease;
        }}
        .st-key-sidebar-navigation button:hover {{
          box-shadow: 0 4px 12px rgba(79, 70, 229, .12);
          transform: translateY(-1px);
        }}
        </style>
        """
    )


def establish_anonymous_session():
    result = api_call("POST", "/api/auth/anonymous-session", authenticated=False)
    if not result:
        st.error("Could not start your study session. Check the backend connection, then retry.")
        if st.button("Retry connection"):
            st.rerun()
        st.stop()
    st.session_state.token = result["access_token"]
    st.session_state.user = result["user"]


def dashboard(*, preview_data=None):
    first_name = st.session_state.user["full_name"].split()[0]
    if first_name == "Demo":
        first_name = "Srija"
    with st.container(key="dashboard-hero"):
        st.title(f"Welcome back, {first_name}")
        st.markdown("Your learning, at a glance.")
    data = preview_data if preview_data is not None else api_call("GET", "/api/tutor/progress")
    if not data:
        return
    actions = st.columns(2)
    actions[0].button(
        "Add study PDFs",
        icon=":material/upload_file:",
        type="primary",
        width="stretch",
        key="dashboard-add-pdfs",
        disabled=preview_data is not None,
        on_click=navigate_to_study_space,
        args=("My PDFs",),
    )
    actions[1].button(
        "Ask your PDFs",
        icon=":material/chat:",
        width="stretch",
        key="dashboard-ask-pdfs",
        disabled=preview_data is not None or not data["total_documents"],
        on_click=navigate_to_study_space,
        args=("Ask my PDFs",),
    )
    if not preview_data and not data["total_documents"]:
        st.info(
            "Upload and process a PDF to unlock questions, quizzes, and revision notes.",
            title="Start with a study PDF",
            icon=":material/upload_file:",
        )
    metrics = st.columns(4)
    metric_cards = (
        ("dashboard-metric-documents", "PDFs", data["total_documents"]),
        ("dashboard-metric-questions", "Questions", data["total_questions"]),
        ("dashboard-metric-quizzes", "Quizzes", data["total_quizzes_completed"]),
        ("dashboard-metric-progress", "Progress", f"{data['learning_progress']}%"),
    )
    for column, (key, label, value) in zip(metrics, metric_cards):
        with column:
            with st.container(key=key):
                st.metric(label, value)
    left, right = st.columns([1.5, 1])
    with left:
        with st.container(key="dashboard-activity-card"):
            st.subheader("Study activity · last 7 days")
            activity = pd.DataFrame(data["activity"])
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "axis"},
                    "color": ["#4f46e5"],
                    "dataset": {"source": activity},
                    "xAxis": {
                        "type": "category",
                        "axisLabel": {"color": "#64748b"},
                        "axisLine": {"lineStyle": {"color": "#dbe2ef"}},
                    },
                    "yAxis": {
                        "type": "value",
                        "minInterval": 1,
                        "axisLabel": {"color": "#64748b"},
                        "splitLine": {"lineStyle": {"color": "#e8edf5"}},
                    },
                    "series": [{
                        "type": "bar",
                        "barMaxWidth": 38,
                        "itemStyle": {"borderRadius": [7, 7, 0, 0]},
                        "encode": {"x": "date", "y": "questions"},
                    }],
                },
                alt="Daily question activity over the last seven days.",
            )
        if data.get("quiz_results"):
            with st.container(key="dashboard-quiz-card"):
                st.subheader("Quiz performance")
                quiz_chart = pd.DataFrame(data["quiz_results"])
                st.echarts_chart(
                    {
                        "tooltip": {"trigger": "axis"},
                        "color": ["#0f766e"],
                        "dataset": {"source": quiz_chart},
                        "xAxis": {
                            "type": "category",
                            "axisLabel": {"color": "#64748b"},
                            "axisLine": {"lineStyle": {"color": "#dbe2ef"}},
                        },
                        "yAxis": {
                            "type": "value",
                            "max": 100,
                            "axisLabel": {"color": "#64748b"},
                            "splitLine": {"lineStyle": {"color": "#e8edf5"}},
                        },
                        "series": [{
                            "type": "bar",
                            "barMaxWidth": 38,
                            "itemStyle": {"borderRadius": [7, 7, 0, 0]},
                            "encode": {"x": "attempt", "y": "score"},
                        }],
                    },
                    alt="Scores across recently completed quizzes.",
                )
    with right:
        with st.container(key="dashboard-pdfs-card"):
            st.subheader("Your recent PDFs")
            if data["recent_documents"]:
                for document in data["recent_documents"]:
                    st.write(f"📄 **{document['filename']}** · {document['status']}")
            else:
                st.info("Upload your first study PDF to get started.")
        with st.container(key="dashboard-conversations-card"):
            st.subheader("Recent conversations")
            if data["recent_conversations"]:
                for message in data["recent_conversations"][:5]:
                    st.caption(message["content"][:120])
            else:
                st.caption("Your questions and tutor chats will appear here.")
    st.progress(data["learning_progress"] / 100, text=f"Overall learning progress: {data['learning_progress']}%")


def navigate_to_study_space(page):
    st.session_state["study_space"] = page


def documents_page():
    st.title("Study library", icon=":material/menu_book:")
    st.caption("Upload PDFs to build a searchable, page-aware study library.")
    st.session_state.setdefault("upload_widget_generation", 0)
    with st.container(border=True):
        st.subheader("Add study PDFs")
        st.write("Upload text-based PDFs. Each file is indexed before it can be searched.")
        files = st.file_uploader(
            "Choose PDF files",
            type=["pdf"],
            accept_multiple_files=True,
            key=f"study-pdf-uploader-{st.session_state.upload_widget_generation}",
        )
        if files:
            st.caption(f"{len(files)} PDF(s) selected.")
            if st.button("Upload and index PDFs", type="primary", icon=":material/upload_file:"):
                payload = [("files", (file.name, file.getvalue(), "application/pdf")) for file in files]
                with st.spinner("Uploading PDFs and building searchable indexes..."):
                    results = api_call("POST", "/api/documents", files=payload)
                if results is not None:
                    st.session_state.last_upload_results = results
                    st.session_state.upload_widget_generation += 1
                    st.rerun()
    if st.session_state.get("last_upload_results") is not None:
        with st.container(border=True):
            st.subheader("Latest upload")
            for item in st.session_state.last_upload_results:
                if item["status"] == "ready":
                    st.success(f"{item['filename']} · {item['page_count']} pages · ready")
                else:
                    st.error(f"{item['filename']} · processing failed: {item['error_message']}")
    documents = api_call("GET", "/api/documents")
    if documents is None:
        return
    if not documents:
        st.info(
            "Your study library is empty. Add a PDF above to ask questions and create revision materials.",
            title="No PDFs yet",
            icon=":material/library_books:",
        )
        return
    st.subheader("Your PDFs")
    for document in documents:
        with st.container(border=True):
            col1, col2, col3, col4 = st.columns([4, 1, 1, 1])
            col1.markdown(f"**{document['filename']}**  \n{document['page_count']} pages")
            metadata = document.get("metadata") or {}
            details = [metadata.get(key) for key in ("title", "author") if metadata.get(key)]
            if details:
                col1.caption(" · ".join(details))
            if document.get("error_message"):
                col1.caption(document["error_message"])
            status = document["status"]
            if status == "ready":
                col2.badge("Ready", icon=":material/check_circle:", color="green")
                col3.caption("Searchable")
            elif status == "failed":
                col2.badge("Failed", icon=":material/error:", color="red")
            else:
                col2.badge("Processing", icon=":material/schedule:", color="orange")
            if col4.button("Delete", key=f"delete-{document['id']}"):
                if api_call("DELETE", f"/api/documents/{document['id']}") is not None:
                    st.rerun()
            preview = st.expander("Preview and download", on_change="rerun")
            if preview.open:
                with preview:
                    pdf_data = download_call(f"/api/documents/{document['id']}/file")
                    if pdf_data is not None:
                        st.download_button(
                            "Download PDF",
                            pdf_data,
                            file_name=document["filename"],
                            key=f"download-{document['id']}",
                            icon=":material/download:",
                        )
                        encoded_pdf = base64.b64encode(pdf_data).decode("ascii")
                        st.iframe(
                            f"data:application/pdf;base64,{encoded_pdf}",
                            height=600,
                            alt=f"Preview of {document['filename']}",
                        )


def ready_documents(documents):
    return [document for document in documents if document["status"] == "ready"]


def require_searchable_documents(documents, key):
    if documents is None:
        return None
    ready = ready_documents(documents)
    if ready:
        return ready
    st.info(
        "Upload and process a PDF before using this feature.",
        title="No searchable PDFs yet",
        icon=":material/upload_file:",
    )
    st.button(
        "Open study library",
        icon=":material/library_books:",
        key=f"{key}-open-library",
        on_click=navigate_to_study_space,
        args=("My PDFs",),
    )
    return None


def select_documents(documents, key):
    return st.multiselect(
        "Use study documents",
        options=documents,
        format_func=lambda document: document["filename"],
        key=key,
    )


def tutor_page(general=False):
    page_title = "General AI tutor" if general else "Ask your PDFs"
    page_icon = ":material/smart_toy:" if general else ":material/forum:"
    st.title(page_title, icon=page_icon)
    st.caption("Choose a level and language. Document answers include supporting PDF pages.")
    level = st.selectbox("Explanation level", ["beginner", "intermediate", "advanced"], index=1)
    language = st.selectbox("Answer language", ["English", "Telugu"], index=0)
    selected = []
    if not general:
        documents = api_call("GET", "/api/documents")
        ready = require_searchable_documents(documents, "ask-pdfs")
        if ready is None:
            return
        selected = select_documents(ready, "ask-documents")
        st.caption("Leave the document picker empty to search all ready PDFs.")
    if "tutor_messages" not in st.session_state:
        st.session_state.tutor_messages = []
    for message in st.session_state.tutor_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("sources"):
                st.caption("Sources: " + ", ".join(f"{source['filename']} · p. {source['page']}" for source in message["sources"]))
    question = st.chat_input("Ask a question or request a step-by-step explanation...")
    if question:
        st.session_state.tutor_messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        endpoint = "/api/tutor/explain" if general else "/api/tutor/ask"
        payload = {
            "question": question,
            "conversation_id": st.session_state.get("conversation_id"),
            "document_ids": [document["id"] for document in selected] if not general else None,
            "level": level,
            "language": language,
        }
        with st.spinner("Searching your PDFs and preparing an answer..." if not general else "Preparing your answer..."):
            result = api_call("POST", endpoint, json=payload)
        if result:
            st.session_state.conversation_id = result["conversation_id"]
            answer = result["answer"]
            sources = result.get("sources", [])
            st.session_state.tutor_messages.append({"role": "assistant", "content": answer, "sources": sources})
            with st.chat_message("assistant"):
                st.markdown(answer)
                if sources:
                    st.caption("Sources: " + ", ".join(f"{source['filename']} · p. {source['page']}" for source in sources))
            st.rerun()


def quiz_page():
    st.title("Quiz studio", icon=":material/quiz:")
    documents = api_call("GET", "/api/documents")
    ready = require_searchable_documents(documents, "quiz")
    if ready is None:
        return
    selected = select_documents(ready, "quiz-documents")
    st.caption("Choose the PDFs to use, or leave the selection empty to use all ready PDFs.")
    with st.form("quiz_generator"):
        topic = st.text_input("Topic", placeholder="e.g. Photosynthesis", max_chars=255, required=True)
        count = st.selectbox("Number of questions", [5, 10, 20])
        difficulty = st.select_slider("Difficulty", ["easy", "medium", "hard"], value="medium")
        generate = st.form_submit_button("Generate quiz", type="primary")
    if generate:
        normalized_topic = topic.strip()
        if len(normalized_topic) < 2:
            st.warning("Enter a quiz topic with at least 2 non-space characters.")
        else:
            with st.spinner("Creating your quiz..."):
                result = api_call(
                    "POST",
                    "/api/tutor/quiz",
                    json={
                        "topic": normalized_topic,
                        "document_ids": [item["id"] for item in selected],
                        "count": count,
                        "difficulty": difficulty,
                    },
                )
            if result:
                st.session_state.active_quiz = result
                st.session_state.quiz_answer_values = {}
                st.session_state.pop("last_quiz_result", None)
    quiz = st.session_state.get("active_quiz")
    if quiz:
        quiz_answer_values = st.session_state.setdefault("quiz_answer_values", {})
        with st.form("quiz_submission_form"):
            for index, question in enumerate(quiz["questions"]):
                answer = st.radio(
                    f"{index + 1}. {question['question']}",
                    options=list(enumerate(question["options"])),
                    format_func=lambda item: item[1],
                    index=None,
                    key=f"quiz-{quiz['attempt_id']}-{index}",
                )
                if answer is not None:
                    quiz_answer_values[index] = answer[0]
            submit = st.form_submit_button("Submit answers")
        if submit:
            answers = [quiz_answer_values.get(i, -1) for i in range(len(quiz["questions"]))]
            if -1 in answers:
                st.warning("Please answer every question before submitting.")
            else:
                with st.spinner("Checking your answers..."):
                    result = api_call(
                        "POST",
                        f"/api/tutor/quiz/{quiz['attempt_id']}/submit",
                        json={"answers": answers},
                    )
                if result:
                    st.session_state.last_quiz_result = result
                    st.session_state.pop("active_quiz", None)
                    st.session_state.pop("quiz_answer_values", None)
                    st.rerun()
    quiz_result = st.session_state.get("last_quiz_result")
    if quiz_result:
        with st.container(border=True):
            st.success(
                f"Score: {quiz_result['score']} / {quiz_result['total']} "
                f"({quiz_result['percentage']:.0f}%)",
                title="Quiz complete",
                icon=":material/emoji_events:",
            )
            st.subheader("Answer review")
            for index, item in enumerate(quiz_result["review"], start=1):
                st.write(f"**{index}. Correct option {item['correct_answer'] + 1}.** {item['explanation']}")


def notes_page():
    st.title("Notes & flashcards", icon=":material/sticky_note_2:")
    documents = api_call("GET", "/api/documents")
    ready = require_searchable_documents(documents, "notes")
    if ready is None:
        return
    selected = select_documents(ready, "notes-documents")
    st.caption("Choose the PDFs to use, or leave the selection empty to use all ready PDFs.")
    topic = st.text_input("Study topic", placeholder="e.g. Cell structure", max_chars=255)
    col1, col2, col3 = st.columns(3, vertical_alignment="bottom")
    if col1.button("Generate exam notes", type="primary"):
        normalized_topic = topic.strip()
        if len(normalized_topic) < 2:
            st.warning("Enter a study topic with at least 2 non-space characters.")
        else:
            with st.spinner("Writing exam notes..."):
                result = api_call(
                    "POST",
                    "/api/tutor/notes",
                    json={"topic": normalized_topic, "document_ids": [item["id"] for item in selected]},
                )
            if result:
                st.session_state.generated_notes = result["notes"]
    count = col2.number_input("Cards", min_value=1, max_value=30, value=10)
    if col3.button("Create flashcards"):
        normalized_topic = topic.strip()
        if len(normalized_topic) < 2:
            st.warning("Enter a study topic with at least 2 non-space characters.")
        else:
            with st.spinner("Creating flashcards..."):
                result = api_call(
                    "POST",
                    "/api/tutor/flashcards",
                    json={
                        "topic": normalized_topic,
                        "document_ids": [item["id"] for item in selected],
                        "count": int(count),
                    },
                )
            if result:
                st.success(f"Created {len(result)} flashcards.")
    if st.session_state.get("generated_notes"):
        st.markdown(st.session_state.generated_notes)
    cards = api_call("GET", "/api/tutor/flashcards")
    if cards:
        st.subheader("Revision cards")
        for card in cards:
            with st.container(border=True):
                st.markdown(f"**Q: {card['question']}**")
                if st.toggle("Flip card", key=f"flip-{card['id']}"):
                    st.write(card["answer"])
                learned, difficult = st.columns(2)
                if learned.button("Mark learned" if not card["learned"] else "Learned ✓", key=f"learned-{card['id']}"):
                    api_call("PATCH", f"/api/tutor/flashcards/{card['id']}", json={"learned": not card["learned"]})
                    st.rerun()
                if difficult.button("Mark difficult" if not card["difficult"] else "Difficult ✓", key=f"difficult-{card['id']}"):
                    api_call("PATCH", f"/api/tutor/flashcards/{card['id']}", json={"difficult": not card["difficult"]})
                    st.rerun()


def main():
    preview_mode = is_preview_mode()
    if preview_mode:
        st.session_state.user = {
            "full_name": "Srija",
            "email": "preview@edumate.ai",
        }
        st.session_state["study_space"] = "Dashboard"
    elif not st.session_state.get("token"):
        establish_anonymous_session()
    with st.sidebar.container(key="sidebar-brand"):
        st.markdown("### :material/school: EduMate AI")
        st.caption("YOUR PERSONAL STUDY SPACE")
        user_email = st.session_state.user["email"]
        if user_email.endswith("@sessions.edumate.ai"):
            st.markdown("**Private study session**")
        else:
            st.markdown(f"**{user_email}**")
    with st.sidebar.container(key="sidebar-appearance"):
        st.caption("APPEARANCE")
        theme = st.selectbox(
            "Color theme",
            ["Light", "Dark"],
            label_visibility="collapsed",
            key="appearance-theme",
        )
    with st.sidebar.container(key="sidebar-navigation"):
        current_page = st.session_state.setdefault("study_space", "Dashboard")
        sections = [
            ("Home", ":material/home:", [("Dashboard", ":material/dashboard:")]),
            ("Library", ":material/library_books:", [("My PDFs", ":material/menu_book:")]),
            (
                "Learn",
                ":material/auto_awesome:",
                [
                    ("Ask my PDFs", ":material/forum:"),
                    ("General tutor", ":material/smart_toy:"),
                ],
            ),
            (
                "Practice",
                ":material/psychology:",
                [
                    ("Quiz studio", ":material/quiz:"),
                    ("Notes & cards", ":material/sticky_note_2:"),
                ],
            ),
        ]
        for section, section_icon, pages in sections:
            st.markdown(f"#### {section_icon} {section}")
            for page_name, icon in pages:
                page_key = page_name.lower().replace(" ", "-").replace("&", "and")
                st.button(
                    page_name,
                    icon=icon,
                    type="primary" if current_page == page_name else "secondary",
                    width="stretch",
                    key=f"sidebar-nav-{page_key}",
                    disabled=preview_mode and page_name != "Dashboard",
                    on_click=navigate_to_study_space,
                    args=(page_name,),
                )
    page = st.session_state["study_space"]
    if preview_mode:
        st.info(
            "UI preview only: dashboard values are sample data. Sign-in, PDFs, tutoring, "
            "quizzes, notes, and saved progress need a deployed API."
        )
    else:
        missing_setting = missing_provider_setting()
        if missing_setting:
            st.warning(f"AI actions need `{missing_setting}` in the Streamlit app's Secrets.")
    if preview_mode:
        if page == "Dashboard":
            dashboard(
                preview_data={
                    "total_documents": 3,
                    "total_questions": 24,
                    "total_quizzes_completed": 4,
                    "learning_progress": 68,
                    "activity": [
                        {"date": "Mon", "questions": 3},
                        {"date": "Tue", "questions": 5},
                        {"date": "Wed", "questions": 2},
                        {"date": "Thu", "questions": 6},
                        {"date": "Fri", "questions": 4},
                        {"date": "Sat", "questions": 3},
                        {"date": "Sun", "questions": 1},
                    ],
                    "quiz_results": [
                        {"attempt": "Quiz 1", "score": 60},
                        {"attempt": "Quiz 2", "score": 80},
                        {"attempt": "Quiz 3", "score": 70},
                        {"attempt": "Quiz 4", "score": 90},
                    ],
                    "recent_documents": [
                        {"filename": "Sample physics notes.pdf", "status": "sample"}
                    ],
                    "recent_conversations": [
                        {"content": "Sample tutor conversation · preview only"}
                    ],
                }
            )
    elif page == "Dashboard":
        dashboard()
    elif page == "My PDFs":
        documents_page()
    elif page == "Ask my PDFs":
        tutor_page()
    elif page == "General tutor":
        tutor_page(general=True)
    elif page == "Quiz studio":
        quiz_page()
    else:
        notes_page()
    style(theme)


main()
