"""
Main Entry Point for GraphRAG Application

This is the main entry point that sets up dependency injection and launches the UI.
"""

import asyncio
import logging
import sys

from config import load_config
from src.infrastructure.graph_db import Neo4jConnection, Neo4jGraphRepository, initialize_schema
from src.infrastructure.llm import OpenAIService
from src.infrastructure.storage import FileChatRepository, FileDocumentRepository
from src.application.services import DocumentService, GraphRAGService, ChatService


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('graphrag.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


async def initialize_application():
    """
    Initialize application with dependency injection.

    Returns:
        Tuple of (document_service, graphrag_service, chat_service, neo4j_connection)
    """
    logger.info("Initializing GraphRAG application...")

    # Load configuration
    config = load_config()
    logger.info("Configuration loaded")

    # Initialize Neo4j connection
    neo4j_conn = Neo4jConnection(
        uri=config.neo4j.uri,
        username=config.neo4j.username,
        password=config.neo4j.password,
        max_connection_pool_size=config.neo4j.max_connection_pool_size,
        connection_timeout=config.neo4j.connection_timeout,
    )

    await neo4j_conn.connect()
    logger.info("Connected to Neo4j")

    # Initialize schema
    await initialize_schema(neo4j_conn)
    logger.info("Neo4j schema initialized")

    # Initialize repositories
    graph_repo = Neo4jGraphRepository(neo4j_conn)
    chat_repo = FileChatRepository(config.storage.chat_sessions_dir)
    doc_repo = FileDocumentRepository(config.storage.documents_dir)
    logger.info("Repositories initialized")

    # Initialize LLM service
    llm_service = OpenAIService(
        api_key=config.openai.api_key,
        embedding_model=config.openai.embedding_model,
        chat_model=config.openai.chat_model,
        temperature=config.openai.temperature,
    )
    logger.info("LLM service initialized")

    # Initialize application services
    document_service = DocumentService(
        document_repo=doc_repo,
        graph_repo=graph_repo,
        llm_service=llm_service,
        chunk_size=config.document_processing.chunk_size,
        chunk_overlap=config.document_processing.chunk_overlap,
    )

    graphrag_service = GraphRAGService(
        graph_repo=graph_repo,
        llm_service=llm_service,
        retrieval_limit=config.document_processing.retrieval_limit,
    )

    chat_service = ChatService(
        chat_repo=chat_repo,
        graphrag_service=graphrag_service,
    )

    logger.info("Application services initialized")
    logger.info("GraphRAG application ready!")

    return document_service, graphrag_service, chat_service, neo4j_conn


async def cleanup(neo4j_conn: Neo4jConnection):
    """
    Clean up resources.

    Args:
        neo4j_conn: Neo4j connection to close
    """
    logger.info("Cleaning up resources...")
    await neo4j_conn.close()
    logger.info("Cleanup complete")


def main():
    """Main entry point"""
    print("""
    ╔═══════════════════════════════════════════════════════╗
    ║                                                       ║
    ║        🧠 GraphRAG Knowledge Base System 🧠          ║
    ║                                                       ║
    ║   Intelligent Document Q&A with Knowledge Graphs     ║
    ║                                                       ║
    ╚═══════════════════════════════════════════════════════╝
    """)

    logger.info("Starting GraphRAG application...")

    try:
        # Initialize application
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        document_service, graphrag_service, chat_service, neo4j_conn = loop.run_until_complete(
            initialize_application()
        )

        # Print startup info
        print("\n✅ Application initialized successfully!")
        print("\n📚 To start the UI, run:")
        print("   streamlit run src/presentation/ui/app.py")
        print("\n📖 Documentation available in docs/")
        print("\n⚙️  Configuration loaded from .env file")
        print("\n" + "="*60 + "\n")

        # Keep running for interactive usage
        print("Press Ctrl+C to exit\n")

        try:
            loop.run_forever()
        except KeyboardInterrupt:
            print("\n\nShutting down...")

        # Cleanup
        loop.run_until_complete(cleanup(neo4j_conn))

    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        print(f"\n❌ Error: {e}")
        print("\nPlease check:")
        print("  1. .env file is configured correctly")
        print("  2. Neo4j is running and accessible")
        print("  3. OPENAI_API_KEY is set")
        sys.exit(1)


if __name__ == "__main__":
    main()
