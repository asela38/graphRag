"""
Streamlit UI for GraphRAG

Two-panel design:
- Left: Document management
- Right: Chat interface
"""

import streamlit as st
import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
import sys
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env file
env_file = project_root / ".env"
if env_file.exists():
    load_dotenv(env_file)
else:
    st.error("⚠️ .env file not found! Please create it from .env.example")
    st.stop()

from src.application.services import DocumentService, ChatService, GraphRAGService
from src.infrastructure.graph_db import Neo4jConnection, Neo4jGraphRepository, initialize_schema
from src.infrastructure.llm import OpenAIService
from src.infrastructure.storage import FileChatRepository, FileDocumentRepository


# Page configuration
st.set_page_config(
    page_title="GraphRAG Knowledge Base",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)


# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.5rem;
        font-weight: bold;
        margin-top: 1rem;
        margin-bottom: 0.5rem;
    }
    .document-card {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f0f2f6;
        margin-bottom: 0.5rem;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 0.5rem;
    }
    .user-message {
        background-color: #e3f2fd;
    }
    .assistant-message {
        background-color: #f5f5f5;
    }
    .source-badge {
        display: inline-block;
        padding: 0.2rem 0.5rem;
        background-color: #4CAF50;
        color: white;
        border-radius: 0.3rem;
        font-size: 0.8rem;
        margin-top: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


def run_async(coro):
    """Helper function to run async code in Streamlit"""
    # Use a persistent event loop stored in session state
    if "event_loop" not in st.session_state:
        # Create a new event loop and set it as the current loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        st.session_state.event_loop = loop
    else:
        loop = st.session_state.event_loop
        asyncio.set_event_loop(loop)

    return loop.run_until_complete(coro)


def initialize_services():
    """Initialize all services with dependency injection"""
    if "services_initialized" in st.session_state:
        return

    # Get environment variables
    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_username = os.getenv("NEO4J_USERNAME", "neo4j")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "password")
    openai_api_key = os.getenv("OPENAI_API_KEY")

    if not openai_api_key:
        st.error("⚠️ OPENAI_API_KEY not set in environment variables")
        st.stop()

    # Initialize infrastructure
    neo4j_conn = Neo4jConnection(neo4j_uri, neo4j_username, neo4j_password)

    # Store connection for cleanup
    st.session_state.neo4j_connection = neo4j_conn

    # Run async initialization
    run_async(neo4j_conn.connect())
    run_async(initialize_schema(neo4j_conn))

    graph_repo = Neo4jGraphRepository(neo4j_conn)
    llm_service = OpenAIService(openai_api_key)
    chat_repo = FileChatRepository()
    doc_repo = FileDocumentRepository()

    # Initialize application services
    st.session_state.document_service = DocumentService(doc_repo, graph_repo, llm_service)
    st.session_state.graphrag_service = GraphRAGService(graph_repo, llm_service)
    st.session_state.chat_service = ChatService(chat_repo, st.session_state.graphrag_service)

    st.session_state.services_initialized = True


def render_header():
    """Render application header"""
    st.markdown('<div class="main-header">🧠 GraphRAG Knowledge Base</div>', unsafe_allow_html=True)
    st.markdown("*Intelligent document Q&A powered by Knowledge Graphs*")
    st.divider()


def render_document_panel():
    """Render left panel for document management"""
    st.markdown('<div class="sub-header">📚 Documents</div>', unsafe_allow_html=True)

    # Document upload section
    with st.expander("➕ Add Document", expanded=False):
        upload_type = st.radio(
            "Upload Type",
            ["PDF File", "Text File", "Paste Text"],
            horizontal=True,
        )

        if upload_type == "PDF File":
            uploaded_file = st.file_uploader("Choose a PDF file", type=["pdf"])
            if uploaded_file and st.button("Process PDF"):
                with st.spinner("Processing PDF..."):
                    # Save uploaded file temporarily
                    temp_path = f"temp_{uploaded_file.name}"
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())

                    # Process document
                    doc = run_async(
                        st.session_state.document_service.process_pdf(temp_path)
                    )

                    # Clean up temp file
                    Path(temp_path).unlink()

                    st.success(f"✅ Processed: {doc.filename}")
                    st.rerun()

        elif upload_type == "Text File":
            uploaded_file = st.file_uploader("Choose a text file", type=["txt", "md"])
            if uploaded_file and st.button("Process Text File"):
                with st.spinner("Processing text file..."):
                    # Save uploaded file temporarily
                    temp_path = f"temp_{uploaded_file.name}"
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())

                    # Process document
                    doc = run_async(
                        st.session_state.document_service.process_text_file(temp_path)
                    )

                    # Clean up temp file
                    Path(temp_path).unlink()

                    st.success(f"✅ Processed: {doc.filename}")
                    st.rerun()

        else:  # Paste Text
            text_content = st.text_area("Paste your text here", height=200)
            if text_content and st.button("Process Text"):
                with st.spinner("Processing text..."):
                    doc = run_async(
                        st.session_state.document_service.process_clipboard_text(text_content)
                    )
                    st.success(f"✅ Processed clipboard text")
                    st.rerun()

    # Document list
    st.markdown("### Recent Documents")

    documents = run_async(
        st.session_state.document_service.list_documents(limit=10)
    )

    if documents:
        for doc in documents:
            with st.container():
                st.markdown(f"""
                <div class="document-card">
                    <strong>{doc.get_display_name()}</strong><br>
                    <small>Chunks: {doc.chunk_count} | Created: {doc.created_at.strftime('%Y-%m-%d %H:%M')}</small>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.info("No documents yet. Upload a document to get started!")

    # Statistics
    st.markdown("### Statistics")
    stats = run_async(st.session_state.document_service.get_document_statistics())

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Documents", stats.get("documents", {}).get("total_count", 0))
    with col2:
        st.metric("Entities", stats.get("graph", {}).get("entity_count", 0))


def render_chat_panel():
    """Render right panel for chat interface"""
    st.markdown('<div class="sub-header">💬 Chat</div>', unsafe_allow_html=True)

    # Initialize chat session
    if "current_session" not in st.session_state:
        session = run_async(st.session_state.chat_service.create_session())
        st.session_state.current_session = session.id

    # Get current session
    session = run_async(
        st.session_state.chat_service.get_session(st.session_state.current_session)
    )

    # Chat messages container
    chat_container = st.container()

    with chat_container:
        if session and session.messages:
            for message in session.messages:
                if message.role.value == "user":
                    st.markdown(f"""
                    <div class="chat-message user-message">
                        <strong>You:</strong><br>
                        {message.content}
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    sources_html = ""
                    if message.has_sources():
                        sources_html = f'<span class="source-badge">📎 {len(message.source_ids)} sources</span>'

                    st.markdown(f"""
                    <div class="chat-message assistant-message">
                        <strong>Assistant:</strong><br>
                        {message.content}<br>
                        {sources_html}
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("👋 Ask a question about your documents!")

    # Chat input
    st.divider()
    user_input = st.chat_input("Ask a question...")

    if user_input:
        with st.spinner("Thinking..."):
            response = run_async(
                st.session_state.chat_service.send_message(
                    st.session_state.current_session,
                    user_input,
                )
            )
            st.rerun()

    # Chat controls
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🗑️ Clear Chat"):
            run_async(
                st.session_state.chat_service.clear_session_history(st.session_state.current_session)
            )
            st.rerun()

    with col2:
        if st.button("➕ New Chat"):
            session = run_async(st.session_state.chat_service.create_session())
            st.session_state.current_session = session.id
            st.rerun()


def main():
    """Main application"""
    # Initialize services
    initialize_services()

    # Render header
    render_header()

    # Two-column layout
    col1, col2 = st.columns([1, 2])

    with col1:
        render_document_panel()

    with col2:
        render_chat_panel()


if __name__ == "__main__":
    main()
