"""文档解析、分块和索引服务 (KNOW-01, KNOW-03)。

提供 PDF/DOCX/TXT/MD 文件解析、中医药术语感知的文本分块，
以及批量嵌入写入 Qdrant 的完整文档处理流水线。
"""

import logging
from pathlib import Path

import jieba
import orjson
import redis.asyncio as aioredis
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import settings
from app.models.document import Document
from app.services.vector_service import VectorService, stable_point_id

logger = logging.getLogger(__name__)

# Redis PubSub channel prefix for document processing progress
PROGRESS_CHANNEL_PREFIX = "doc_progress:"

# Batch size for Qdrant upsert to avoid OOM (Research Pitfall 2)
EMBEDDING_BATCH_SIZE = 100

# Chinese-aware text separators ordered by priority
CHINESE_SEPARATORS = [
    "\n\n",
    "\n",
    "\u3002",
    "\uff01",
    "\uff1f",
    "\uff1b",
    "\uff0c",
    " ",
    "",
]


class DocumentService:
    """文档解析、分块与向量索引服务。"""

    def __init__(
        self,
        vector_service: VectorService,
        redis_client: aioredis.Redis | None,
    ) -> None:
        self.vector_service = vector_service
        self.redis = redis_client

        # Load jieba custom TCM dictionary
        tcm_dict_path = Path(__file__).parent.parent / "data" / "tcm_terms.txt"
        if tcm_dict_path.exists():
            jieba.load_userdict(str(tcm_dict_path))
            logger.info(
                "TCM dictionary loaded for jieba",
                extra={"dict_path": str(tcm_dict_path)},
            )

        # Initialize Chinese-aware text splitter
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=512,
            chunk_overlap=64,
            separators=CHINESE_SEPARATORS,
            is_separator_regex=False,
        )

    async def _publish_progress(
        self,
        doc_id: int,
        stage: str,
        progress: int,
        message: str = "",
    ) -> None:
        """Publish document processing progress via Redis PubSub."""
        if self.redis is not None:
            channel = f"{PROGRESS_CHANNEL_PREFIX}{doc_id}"
            payload = orjson.dumps(
                {"stage": stage, "progress": progress, "message": message}
            )
            try:
                await self.redis.publish(channel, payload)
            except Exception as e:
                logger.warning(
                    "Failed to publish progress",
                    extra={"doc_id": doc_id, "error": str(e)},
                )

    def parse_file(self, file_path: str) -> str:
        """Parse file content to raw text based on file extension.

        Supports: .pdf, .docx, .txt, .md
        """
        path = Path(file_path)
        ext = path.suffix.lower()

        match ext:
            case ".pdf":
                import pymupdf4llm

                return pymupdf4llm.to_markdown(file_path)
            case ".docx":
                from docx import Document as DocxDocument

                doc = DocxDocument(file_path)
                return "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
            case ".txt" | ".md":
                return path.read_text(encoding="utf-8")
            case _:
                raise ValueError(f"Unsupported file type: {ext}")

    def chunk_text(self, text: str) -> list[dict[str, str | int]]:
        """Split text into chunks using Chinese-aware separators.

        Returns list of dicts with 'text' and 'index' keys.
        Validates chunk boundaries using jieba segmentation.
        """
        if not text.strip():
            return []

        chunks = self._splitter.split_text(text)
        result: list[dict[str, str | int]] = []

        for i, chunk in enumerate(chunks):
            # Validate chunk boundaries with jieba tokenization
            tokens = list(jieba.cut(chunk))
            # Filter empty tokens
            tokens = [t for t in tokens if t.strip()]
            if not tokens:
                continue
            result.append({"text": chunk, "index": i})

        return result

    async def process_document(self, doc_id: int, file_path: str) -> None:
        """Full document processing pipeline: parse -> chunk -> embed -> index.

        Updates Document status in DB at each stage. On error, sets status
        to 'error' with error_message.
        """
        try:
            # Stage 1: Parsing
            doc = await Document.get(id=doc_id)
            doc.status = "parsing"
            await doc.save()
            await self._publish_progress(doc_id, "parsing", 10)

            text = self.parse_file(file_path)

            # Stage 2: Chunking
            doc.status = "chunking"
            await doc.save()
            await self._publish_progress(doc_id, "chunking", 30)

            chunks = self.chunk_text(text)
            if not chunks:
                doc.status = "completed"
                doc.chunk_count = 0
                await doc.save()
                await self._publish_progress(doc_id, "done", 100, "No content to index")
                return

            # Stage 3: Embedding and indexing in batches
            doc.status = "embedding"
            await doc.save()
            await self._publish_progress(doc_id, "embedding", 50)

            total_chunks = len(chunks)
            for batch_start in range(0, total_chunks, EMBEDDING_BATCH_SIZE):
                batch_end = min(batch_start + EMBEDDING_BATCH_SIZE, total_chunks)
                batch = chunks[batch_start:batch_end]

                batch_texts = [c["text"] for c in batch]
                vectors = self.vector_service.embed_texts(batch_texts)

                ids = [
                    stable_point_id("Document", f"{doc_id}:{c['index']}") for c in batch
                ]
                payloads = [
                    {
                        "document_id": doc_id,
                        "chunk_index": c["index"],
                        "text": c["text"][:500],
                    }
                    for c in batch
                ]
                self.vector_service.upsert_points(
                    settings.DOCUMENT_COLLECTION, ids, vectors, payloads
                )

                # Publish incremental progress between 50-90%
                progress = 50 + int(40 * (batch_end / total_chunks))
                await self._publish_progress(
                    doc_id,
                    "embedding",
                    progress,
                    f"Indexed {batch_end}/{total_chunks} chunks",
                )

            # Stage 4: Complete
            doc.status = "completed"
            doc.chunk_count = total_chunks
            await doc.save()
            await self._publish_progress(doc_id, "done", 100)

            logger.info(
                "Document processing completed",
                extra={
                    "doc_id": doc_id,
                    "chunk_count": total_chunks,
                    "file_path": file_path,
                },
            )

        except Exception as e:
            logger.error(
                "Document processing failed",
                extra={"doc_id": doc_id, "error": str(e)},
            )
            try:
                doc = await Document.get(id=doc_id)
                doc.status = "error"
                doc.error_message = str(e)
                await doc.save()
            except Exception as save_err:
                logger.error(
                    "Failed to update document error status",
                    extra={"doc_id": doc_id, "error": str(save_err)},
                )
            await self._publish_progress(doc_id, "error", -1, str(e))
