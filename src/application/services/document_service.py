"""
Document Service

Orchestrates document processing: loading, chunking, embedding, entity extraction.
"""

import logging
from typing import List

from ...domain.entities import Document, Chunk
from ...domain.repositories import IDocumentRepository, IGraphRepository, ILLMService
from ...infrastructure.document_loaders import PDFLoader, TextLoader
from ...infrastructure.text_processing import RecursiveTextSplitter
from ...infrastructure.extraction import EntityExtractor


logger = logging.getLogger(__name__)


class DocumentService:
    """
    Application service for document processing.

    Orchestrates the full document ingestion pipeline:
    1. Load document
    2. Split into chunks
    3. Generate embeddings
    4. Extract entities and relationships
    5. Store in graph database
    """

    def __init__(
        self,
        document_repo: IDocumentRepository,
        graph_repo: IGraphRepository,
        llm_service: ILLMService,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ):
        """
        Initialize document service.

        Args:
            document_repo: Document repository
            graph_repo: Graph repository
            llm_service: LLM service
            chunk_size: Target chunk size
            chunk_overlap: Overlap between chunks
        """
        self.document_repo = document_repo
        self.graph_repo = graph_repo
        self.llm_service = llm_service

        # Initialize components
        self.pdf_loader = PDFLoader()
        self.text_loader = TextLoader()
        self.text_splitter = RecursiveTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        self.entity_extractor = EntityExtractor(llm_service)

        logger.info("Document service initialized")

    async def process_pdf(self, file_path: str) -> Document:
        """
        Process a PDF document.

        Args:
            file_path: Path to PDF file

        Returns:
            Processed Document
        """
        logger.info(f"Processing PDF: {file_path}")

        # Load PDF
        document = await self.pdf_loader.load(file_path)

        # Process document
        await self._process_document(document)

        logger.info(f"PDF processed: {document.id}")
        return document

    async def process_text_file(self, file_path: str) -> Document:
        """
        Process a text file.

        Args:
            file_path: Path to text file

        Returns:
            Processed Document
        """
        logger.info(f"Processing text file: {file_path}")

        # Load text file
        document = await self.text_loader.load(file_path)

        # Process document
        await self._process_document(document)

        logger.info(f"Text file processed: {document.id}")
        return document

    async def process_clipboard_text(self, text: str) -> Document:
        """
        Process clipboard text.

        Args:
            text: Text content

        Returns:
            Processed Document
        """
        logger.info(f"Processing clipboard text ({len(text)} chars)")

        # Load from clipboard
        document = await self.text_loader._load_from_clipboard(text)

        # Process document
        await self._process_document(document)

        logger.info(f"Clipboard text processed: {document.id}")
        return document

    async def _process_document(self, document: Document) -> None:
        """
        Process a document through the full pipeline.

        Args:
            document: Document to process
        """
        # 1. Save document
        await self.document_repo.save_document(document)

        # 2. Split into chunks
        chunks = self.text_splitter.create_chunks(
            text=document.content,
            parent_document_id=document.id,
        )

        logger.info(f"Created {len(chunks)} chunks")

        # 3. Generate embeddings for chunks
        await self._generate_chunk_embeddings(chunks)

        # 4. Save chunks to graph
        await self.graph_repo.save_chunks(chunks)

        # 5. Extract entities and relationships
        entities, triplets = await self.entity_extractor.extract_from_chunks(chunks)

        logger.info(f"Extracted {len(entities)} entities, {len(triplets)} relationships")

        # 6. Generate embeddings for entities (optional)
        await self._generate_entity_embeddings(entities)

        # 7. Save entities to graph
        await self.graph_repo.save_entities(entities)

        # 8. Create entity name -> ID map
        entity_map = {e.name.lower().strip(): e.id for e in entities}

        # 9. Convert triplets to relationships
        relationships = self.entity_extractor.create_relationships_from_triplets(
            triplets,
            entity_map,
        )

        # 10. Save relationships to graph
        await self.graph_repo.create_relationships(relationships)

        logger.info(f"Document processing complete: {document.id}")

    async def _generate_chunk_embeddings(self, chunks: List[Chunk]) -> None:
        """
        Generate embeddings for chunks.

        Args:
            chunks: List of chunks
        """
        logger.info(f"Generating embeddings for {len(chunks)} chunks")

        # Extract texts
        texts = [chunk.content for chunk in chunks]

        # Generate embeddings in batch
        embeddings = await self.llm_service.generate_embeddings(texts)

        # Assign embeddings to chunks
        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding.to_list()

        logger.info(f"Generated {len(embeddings)} embeddings")

    async def _generate_entity_embeddings(self, entities: List) -> None:
        """
        Generate embeddings for entities (optional).

        Args:
            entities: List of entities
        """
        logger.info(f"Generating embeddings for {len(entities)} entities")

        # Create entity text (name + description)
        texts = [f"{e.name}: {e.description}" for e in entities]

        # Generate embeddings in batch
        embeddings = await self.llm_service.generate_embeddings(texts)

        # Assign embeddings to entities
        for entity, embedding in zip(entities, embeddings):
            entity.embedding = embedding.to_list()

        logger.info(f"Generated {len(embeddings)} entity embeddings")

    async def delete_document(self, document_id: str) -> None:
        """
        Delete a document and all associated data.

        Args:
            document_id: Document ID to delete
        """
        logger.info(f"Deleting document: {document_id}")

        # Delete from graph (chunks, entities, relationships)
        await self.graph_repo.delete_document_data(document_id)

        # Delete from document repository
        await self.document_repo.delete_document(document_id)

        logger.info(f"Document deleted: {document_id}")

    async def list_documents(self, limit: int = 20) -> List[Document]:
        """
        List recent documents.

        Args:
            limit: Maximum number of documents

        Returns:
            List of documents
        """
        return await self.document_repo.list_documents(limit=limit)

    async def get_document_statistics(self) -> dict:
        """
        Get statistics about documents and graph.

        Returns:
            Dict with statistics
        """
        doc_stats = await self.document_repo.get_document_statistics()
        graph_stats = await self.graph_repo.get_statistics()

        return {
            "documents": doc_stats,
            "graph": graph_stats,
        }
