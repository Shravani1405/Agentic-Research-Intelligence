
import os
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

st.set_page_config(
    page_title="ARI | Research Intelligence",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

    :root {
        --page: #F5F3EE;
        --surface: #FFFFFF;
        --ink: #292D2B;
        --muted: #737A75;
        --green: #244B43;
        --green-hover: #315F54;
        --sage: #DCE6DF;
        --border: #E5E4DD;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
        color: var(--ink);
    }

    .stApp {
        background: var(--page);
        color: var(--ink);
    }

    [data-testid="stHeader"] {
        background: var(--page);
    }

    .block-container {
        max-width: 1180px;
        padding-top: 2.2rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3 {
        font-family: 'Manrope', sans-serif !important;
        color: var(--ink) !important;
        letter-spacing: -0.6px;
    }

    h1 {
        font-size: 2.15rem !important;
        font-weight: 800 !important;
    }

    h2 {
        font-size: 1.45rem !important;
        font-weight: 700 !important;
    }

    h3 {
        font-size: 1.05rem !important;
        font-weight: 700 !important;
    }

    p, label, .stMarkdown {
        color: #414944;
    }

    /* Sidebar */

    [data-testid="stSidebar"] {
        background: #ECEBE4;
        border-right: 1px solid var(--border);
    }

    [data-testid="stSidebar"] h2 {
        font-size: 1.1rem !important;
    }

    /* Main header */

    .hero {
        padding: 1.6rem 0 1.4rem 0;
        border-bottom: 1px solid var(--border);
        margin-bottom: 1.8rem;
    }

    .hero-label {
        color: var(--green);
        font-size: 0.73rem;
        font-weight: 700;
        letter-spacing: 2px;
        text-transform: uppercase;
        margin-bottom: 0.5rem;
    }

    .hero-title {
        font-family: 'Manrope', sans-serif;
        color: var(--ink);
        font-size: 2.4rem;
        font-weight: 800;
        letter-spacing: -1.5px;
        line-height: 1.2;
    }

    .hero-description {
        color: var(--muted);
        font-size: 0.98rem;
        margin-top: 0.55rem;
    }

    .section-caption {
        color: var(--muted);
        font-size: 0.86rem;
        margin-top: -0.45rem;
        margin-bottom: 1.2rem;
    }

    /* Buttons: explicit foreground/background contrast */

    .stButton > button,
    .stDownloadButton > button {
        background: #FFFFFF !important;
        color: var(--green) !important;
        border: 1px solid #C9D3CC !important;
        border-radius: 7px !important;
        min-height: 2.55rem;
        font-weight: 600 !important;
        transition: background 0.15s ease, border-color 0.15s ease;
    }

    .stButton > button *,
    .stDownloadButton > button * {
        color: inherit !important;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        background: #EDF2ED !important;
        color: #183D34 !important;
        border-color: #AABDB1 !important;
    }

    /* Primary buttons */

    .stButton > button[kind="primary"],
    .stButton > button[data-testid="stBaseButton-primary"] {
        background: var(--green) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--green) !important;
    }

    .stButton > button[kind="primary"] *,
    .stButton > button[data-testid="stBaseButton-primary"] * {
        color: #FFFFFF !important;
    }

    .stButton > button[kind="primary"]:hover,
    .stButton > button[data-testid="stBaseButton-primary"]:hover {
        background: var(--green-hover) !important;
        color: #FFFFFF !important;
        border-color: var(--green-hover) !important;
    }

    .stButton > button:disabled {
        background: #E8E8E2 !important;
        color: #858A85 !important;
        border-color: #DEDED7 !important;
        opacity: 1 !important;
    }

    /* Inputs */

    .stTextArea textarea,
    .stTextInput input {
        background: #FFFFFF !important;
        color: var(--ink) !important;
        border: 1px solid #D8D9D1 !important;
        border-radius: 7px !important;
    }

    .stTextArea textarea:focus,
    .stTextInput input:focus {
        border-color: var(--green) !important;
        box-shadow: 0 0 0 1px var(--green) !important;
    }

    [data-baseweb="select"] > div {
        background: #FFFFFF !important;
        border-color: #D8D9D1 !important;
        color: var(--ink) !important;
    }

    /* Tabs */

    div[data-baseweb="tab-list"] {
        gap: 1.2rem;
        border-bottom: 1px solid var(--border);
    }

    button[data-baseweb="tab"] {
        color: var(--muted) !important;
        font-weight: 600;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        color: var(--green) !important;
        border-bottom-color: var(--green) !important;
    }

    /* Expanders and cards */

    [data-testid="stExpander"] {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 8px;
    }

    [data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 0.9rem;
    }

    [data-testid="stMetricLabel"] {
        color: var(--muted) !important;
    }

    [data-testid="stMetricValue"] {
        color: var(--ink) !important;
    }

    .answer-panel {
        background: #FFFFFF;
        color: var(--ink);
        border: 1px solid var(--border);
        border-left: 3px solid var(--green);
        border-radius: 8px;
        padding: 1.2rem 1.35rem;
        margin: 0.8rem 0 1.2rem 0;
    }

    .answer-panel p,
    .answer-panel li,
    .answer-panel strong,
    .answer-panel h1,
    .answer-panel h2,
    .answer-panel h3 {
        color: var(--ink) !important;
    }

    /* Footer */

    .footer {
        border-top: 1px solid var(--border);
        padding-top: 1rem;
        margin-top: 3rem;
        color: #858B84;
        font-size: 0.78rem;
        text-align: center;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_error_message(error):
    try:
        return error.response.json().get("detail", str(error))
    except (ValueError, AttributeError):
        return str(error)


def display_sources(sources):
    if not sources:
        st.info("No source references were returned.")
        return

    st.write(f"Retrieved evidence: **{len(sources)} passages**")

    for index, source in enumerate(sources, start=1):
        title = (
            f"Source {index} · {source.get('source', 'Unknown document')}"
            f" · Page {source.get('page_number', 'N/A')}"
        )

        with st.expander(title):
            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Page",
                source.get("page_number", "N/A")
            )

            col2.metric(
                "Chunk ID",
                source.get("chunk_id", "N/A")
            )

            col3.metric(
                "Relevance",
                f"{source.get('score', 0):.4f}"
            )

            st.caption(
                f"Document ID: {source.get('document_id', 'N/A')}"
            )


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    """
    <div class="hero">
        <div class="hero-label">ARI / RESEARCH WORKSPACE</div>
        <div class="hero-title">Research Intelligence</div>
        <div class="hero-description">
            Explore technical documents, retrieve evidence,
            and generate structured research insights.
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# BACKEND CONNECTION
# --------------------------------------------------

st.sidebar.markdown("## System status")

try:
    health_response = requests.get(
        f"{API_URL}/api/v1/health",
        timeout=10
    )
    health_response.raise_for_status()

    st.sidebar.success("Backend connected")

except requests.RequestException:
    st.sidebar.error("Backend unavailable")
    st.error("Unable to connect to the backend. Start FastAPI and refresh.")
    st.stop()


# --------------------------------------------------
# LOAD DOCUMENTS
# --------------------------------------------------

try:
    response = requests.get(
        f"{API_URL}/api/v1/documents",
        timeout=20
    )
    response.raise_for_status()

    documents = response.json().get("documents", [])

except requests.RequestException as error:
    documents = []
    st.error(f"Could not load documents: {error}")


# --------------------------------------------------
# SHARED DOCUMENT SELECTION
# --------------------------------------------------

st.sidebar.divider()
st.sidebar.markdown("## Research scope")

document_lookup = {
    document["document_id"]: document
    for document in documents
}

document_options = [None] + list(document_lookup.keys())

if (
    "selected_document_id" in st.session_state
    and st.session_state["selected_document_id"] not in document_options
):
    st.session_state["selected_document_id"] = None

selected_document_id = st.sidebar.selectbox(
    "Search within",
    options=document_options,
    format_func=lambda value: (
        "All uploaded documents"
        if value is None
        else document_lookup[value]["filename"]
    ),
    key="selected_document_id"
)

if selected_document_id is None:
    st.sidebar.caption("Searching across all uploaded documents.")
else:
    st.sidebar.caption("Searching within the selected document.")

st.sidebar.divider()
st.sidebar.caption("Agentic Research Intelligence Platform")


# --------------------------------------------------
# MAIN NAVIGATION
# --------------------------------------------------

library_tab, assistant_tab, agent_tab = st.tabs(
    [
        "Document Library",
        "Research Assistant",
        "Agentic Research"
    ]
)


# ==================================================
# TAB 1: DOCUMENT LIBRARY
# ==================================================

with library_tab:

    st.header("Document Library")
    st.markdown(
        '<div class="section-caption">Upload and manage your research documents.</div>',
        unsafe_allow_html=True
    )

    # Upload
    st.subheader("Upload a research paper")

    uploaded_file = st.file_uploader(
        "Select a PDF document",
        type=["pdf"],
        help="Maximum supported file size: 20 MB."
    )

    if st.button("Upload and process PDF", type="primary"):

        if uploaded_file is None:
            st.warning("Please select a PDF first.")

        else:
            try:
                with st.spinner(
                    "Processing document and generating embeddings..."
                ):
                    response = requests.post(
                        f"{API_URL}/api/v1/documents/upload",
                        files={
                            "file": (
                                uploaded_file.name,
                                uploaded_file.getvalue(),
                                "application/pdf"
                            )
                        },
                        timeout=240
                    )

                    response.raise_for_status()
                    result = response.json()

                st.success("Document uploaded successfully.")

                col1, col2, col3 = st.columns(3)

                col1.metric("Pages", result["total_pages"])
                col2.metric("Chunks", result["stored_chunks"])
                col3.metric("Status", "Processed")

                st.rerun()

            except requests.HTTPError as error:
                st.error(
                    f"Upload failed: {get_error_message(error)}"
                )

            except requests.RequestException as error:
                st.error(f"Connection error: {error}")

    st.divider()

    # Document list
    st.subheader("Uploaded documents")

    if documents:

        st.caption(f"{len(documents)} document(s) available")

        for document in documents:

            with st.expander(document["filename"]):

                col1, col2, col3 = st.columns(3)

                col1.metric("Pages", document["total_pages"])
                col2.metric("Chunks", document["total_chunks"])
                col3.metric(
                    "Document ID",
                    document["document_id"][:8] + "..."
                )

                st.caption(
                    f"Full ID: {document['document_id']}"
                )

        st.divider()

        # Delete
        st.subheader("Delete a document")

        deletable_documents = {
            document["document_id"]: document["filename"]
            for document in documents
        }

        delete_id = st.selectbox(
            "Choose a document to delete",
            options=list(deletable_documents.keys()),
            format_func=lambda value: deletable_documents[value],
            key="delete_document_id"
        )

        confirm_delete = st.checkbox(
            "I understand that this action is permanent.",
            key="confirm_document_delete"
        )

        if st.button(
            "Delete selected document",
            disabled=not confirm_delete
        ):

            try:
                with st.spinner("Deleting document..."):

                    response = requests.delete(
                        f"{API_URL}/api/v1/documents/{delete_id}",
                        timeout=30
                    )

                    response.raise_for_status()
                    result = response.json()

                st.success(result["message"])
                st.rerun()

            except requests.HTTPError as error:
                st.error(
                    f"Deletion failed: {get_error_message(error)}"
                )

            except requests.RequestException as error:
                st.error(f"Connection error: {error}")

    else:
        st.info(
            "Your document library is empty. Upload a research paper to begin."
        )


# ==================================================
# TAB 2: STANDARD RAG RESEARCH ASSISTANT
# ==================================================

with assistant_tab:

    st.header("Research Assistant")

    st.markdown(
        '<div class="section-caption">Ask questions and retrieve relevant information from your documents.</div>',
        unsafe_allow_html=True
    )

    question = st.text_area(
        "Research question",
        placeholder="Explain the architecture of the proposed system...",
        height=120,
        key="standard_rag_question"
    )

    if st.button("Generate answer", type="primary"):

        if not question.strip():
            st.warning("Please enter a research question.")

        elif not documents:
            st.warning("Upload a document before starting research.")

        else:

            payload = {
                "question": question,
                "document_id": selected_document_id
            }

            try:
                with st.spinner(
                    "Searching documents and generating an answer..."
                ):

                    response = requests.post(
                        f"{API_URL}/api/v1/rag/ask",
                        json=payload,
                        timeout=180
                    )

                    response.raise_for_status()
                    result = response.json()

                st.success("Answer generated successfully.")

                st.subheader("Answer")

                st.markdown(
                    f'<div class="answer-panel">{result["answer"]}</div>',
                    unsafe_allow_html=True
                )

                st.subheader("Source references")

                display_sources(result.get("sources", []))

            except requests.HTTPError as error:
                st.error(
                    f"Research request failed: {get_error_message(error)}"
                )

            except requests.RequestException as error:
                st.error(f"Connection error: {error}")


# ==================================================
# TAB 3: AGENTIC RESEARCH
# ==================================================

with agent_tab:

    st.header("Agentic Research")

    st.markdown(
        '<div class="section-caption">An autonomous research workflow powered by LangGraph, semantic retrieval, and evidence verification.</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Research query")

    agent_question = st.text_area(
        "What would you like to investigate?",
        placeholder=(
            "Explain the architecture of the proposed system "
            "and identify its main components."
        ),
        height=130,
        key="agent_research_question"
    )

    st.caption(
        "The agent will plan the research, retrieve evidence, "
        "analyze the passages, and verify its answer."
    )

    run_agent = st.button(
        "Run agentic research",
        type="primary",
        key="run_agent_research"
    )

    if run_agent:

        if not agent_question.strip():
            st.warning("Please enter a research question.")

        elif not documents:
            st.warning("Upload a document before starting research.")

        else:

            payload = {
                "question": agent_question,
                "document_id": selected_document_id
            }

            try:
                with st.spinner(
                    "The research agent is planning, retrieving, "
                    "analyzing, and verifying evidence..."
                ):

                    response = requests.post(
                        f"{API_URL}/api/v1/agent/research",
                        json=payload,
                        timeout=300
                    )

                    response.raise_for_status()
                    result = response.json()

                st.session_state["agent_research_result"] = result

                st.success("Agentic research completed.")

            except requests.HTTPError as error:
                st.error(
                    f"Agent research failed: {get_error_message(error)}"
                )

            except requests.Timeout:
                st.error(
                    "The research request timed out. "
                    "Check the backend before trying again."
                )

            except requests.RequestException as error:
                st.error(f"Connection error: {error}")

    # --------------------------------------------------
    # DISPLAY AGENT RESULTS
    # --------------------------------------------------

    result = st.session_state.get("agent_research_result")

    if result:

        st.divider()

        st.subheader("Research overview")

        metric1, metric2, metric3 = st.columns(3)

        metric1.metric(
            "Evidence passages",
            len(result.get("sources", []))
        )

        metric2.metric(
            "Retrieval iterations",
            result.get("iterations", 0)
        )

        verification = result.get("verification", {})
        supported = verification.get("supported", False)

        metric3.metric(
            "Evidence status",
            "Supported" if supported else "Needs review"
        )

        # Research plan
        st.divider()
        st.subheader("Research plan")

        plan = result.get("plan", [])

        if plan:
            for index, step in enumerate(plan, start=1):
                st.markdown(f"**{index}.** {step}")
        else:
            st.info("No research plan was returned.")

        # Final answer
        st.divider()
        st.subheader("Research findings")

        st.markdown(
            f'<div class="answer-panel">{result.get("answer", "")}</div>',
            unsafe_allow_html=True
        )

        # Verification
        st.divider()
        st.subheader("Evidence verification")

        if supported:
            st.success("The answer passed evidence verification.")
        else:
            st.warning(
                "The answer requires further evidence review."
            )

        st.write(
            verification.get(
                "reason",
                "No verification explanation was returned."
            )
        )

        invalid_citations = verification.get(
            "invalid_citations", []
        )

        if invalid_citations:
            st.error(
                "Invalid citation references: "
                + ", ".join(invalid_citations)
            )

        # Sources
        st.divider()
        st.subheader("Retrieved source passages")

        display_sources(result.get("sources", []))


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown(
    """
    <div class="footer">
        ARI · Agentic Research Intelligence Platform · Development Version
    </div>
    """,
    unsafe_allow_html=True
)
