import asyncio
from uuid import UUID
from typing import List

from app.workers.celery_app import celery_app
from app.infrastructure.database.database import get_db_session
from app.infrastructure.database.document_repository_impl import (
    DocumentRepository,
    DocumentChunkRepository,
)
from app.infrastructure.llm.ollama_client import OllamaClient
from app.infrastructure.cache.redis_cache import cache
from app.domain.entities.document import DocumentChunk, DocumentStatus
from app.domain.services.document_processor import DocumentProcessorService
from app.core.config.settings import get_settings
from app.core.logging.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()


def run_async(coro):
    """Helper para executar coroutines em contexto síncrono."""
    return asyncio.run(coro)


@celery_app.task(bind=True, max_retries=3)
def process_document_task(self, document_id: str):
    """Task assíncrona para processar documento."""

    async def _process():
        async with get_db_session() as session:
            doc_repo = DocumentRepository(session)
            chunk_repo = DocumentChunkRepository(session)
            llm_client = OllamaClient()
            processor = DocumentProcessorService()

            document_id_uuid = UUID(document_id)

            try:
                # Obtém documento
                document = await doc_repo.get_by_id(document_id_uuid)
                if not document:
                    raise ValueError(f"Document {document_id} not found")

                # Atualiza status
                document.mark_as_processing()
                await doc_repo.update(document)

                # Notifica progresso
                await cache.publish(
                    f"document:{document_id}",
                    {"status": "processing", "progress": 10},
                )

                # Lê arquivo
                with open(document.file_path, "rb") as f:
                    file_content = f.read()

                # Extrai texto
                extracted = processor.process(file_content, document.mime_type)

                await cache.publish(
                    f"document:{document_id}",
                    {"status": "extracting", "progress": 30},
                )

                # Atualiza documento com conteúdo
                document.content = extracted.text
                document.metadata.update({
                    "pages": extracted.pages_count,
                    "tables": len(extracted.tables),
                    "images": extracted.images_count,
                })

                # Divide em chunks
                chunks_data = processor.chunk_text(
                    extracted.text,
                    chunk_size=settings.CHUNK_SIZE,
                    overlap=settings.CHUNK_OVERLAP,
                )

                await cache.publish(
                    f"document:{document_id}",
                    {"status": "chunking", "progress": 50, "total_chunks": len(chunks_data)},
                )

                # Cria chunks
                chunks = [
                    DocumentChunk(
                        document_id=document_id_uuid,
                        content=chunk["content"],
                        chunk_index=chunk["index"],
                        start_char=chunk["start_char"],
                        end_char=chunk["end_char"],
                        metadata={"preview": chunk["content"][:100]},
                    )
                    for chunk in chunks_data
                ]

                # Gera embeddings em batch
                batch_size = 10
                for i in range(0, len(chunks), batch_size):
                    batch = chunks[i : i + batch_size]
                    texts = [c.content for c in batch]

                    embeddings = await llm_client.generate_embeddings_batch(texts)

                    for chunk, embedding in zip(batch, embeddings):
                        chunk.set_embedding(embedding)

                    progress = 50 + (i / len(chunks)) * 40
                    await cache.publish(
                        f"document:{document_id}",
                        {
                            "status": "embedding",
                            "progress": int(progress),
                            "processed": i + len(batch),
                            "total": len(chunks),
                        },
                    )

                # Salva chunks
                await chunk_repo.create_batch(chunks)

                # Marca como completo
                document.mark_as_completed(extracted.text)
                await doc_repo.update(document)

                await cache.publish(
                    f"document:{document_id}",
                    {"status": "completed", "progress": 100},
                )

                logger.info(
                    "Document processed successfully",
                    document_id=document_id,
                    chunks=len(chunks),
                )

                return {
                    "status": "success",
                    "document_id": document_id,
                    "chunks": len(chunks),
                }

            except Exception as e:
                logger.error("Document processing failed", error=str(e), document_id=document_id)

                # Atualiza status para falha
                document = await doc_repo.get_by_id(document_id_uuid)
                if document:
                    document.mark_as_failed(str(e))
                    await doc_repo.update(document)

                await cache.publish(
                    f"document:{document_id}",
                    {"status": "failed", "error": str(e)},
                )

                # Retry
                raise self.retry(exc=e, countdown=60)

    return run_async(_process())
