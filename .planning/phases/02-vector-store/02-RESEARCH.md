# Phase 2: Vector Store - Research

**Researched:** 2026-04-02
**Domain:** Vector database deployment, Chinese text embedding, semantic search pipeline
**Confidence:** HIGH

## Summary

Phase 2 builds a validated semantic search layer over the existing TCM knowledge graph. The work involves three pillars: (1) deploying Qdrant as a Docker container alongside the existing Neo4j, (2) embedding all Drug/Ingredient/Symptom nodes from Neo4j using bge-large-zh-v1.5 running locally on GPU, and (3) validating retrieval quality through a 50-pair TCM synonym benchmark with cosine similarity > 0.75.

The technology stack is mature and well-documented. Qdrant (v1.17.1) provides straightforward Python SDK for collection management and idempotent upserts. sentence-transformers (v5.3.0) loads bge-large-zh-v1.5 with a single line and produces 1024-dim vectors. The RTX 4060 Laptop GPU (8GB VRAM) has ample capacity for this model (~1.3GB in FP32, ~621MB in FP16). The primary risk is whether bge-large-zh-v1.5 achieves the 40/50 synonym threshold on domain-specific TCM terms -- this must be validated before committing to full indexing.

**Primary recommendation:** Deploy Qdrant v1.17.1 via Docker, use sentence-transformers 5.3.0 with bge-large-zh-v1.5 on GPU (FP16), create 3 collections with Cosine distance, use neo4j_id-based point IDs for idempotent upserts, and run the synonym benchmark first before full indexing.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Use bge-large-zh-v1.5 locally deployed (sentence-transformers), 1024-dim vectors
- **D-02:** User has NVIDIA GPU, use GPU-accelerated batch embedding
- **D-03:** Do not use Alibaba text-embedding-v3 API -- local model to avoid network dependency and API cost
- **D-04:** 3 separate collections by node type: tcm_drugs / tcm_ingredients / tcm_symptoms
- **D-05:** Payload schema includes: name, neo4j_id, properties (type-specific fields)
- **D-06:** Vector dimension 1024 (bge-large-zh-v1.5 output), distance metric decided by researcher (cosine recommended)
- **D-07:** Create independent embed_to_qdrant.py script (do not extend existing init_db_data.py)
- **D-08:** Data flow: Neo4j read nodes -> bge-large-zh-v1.5 generate embedding -> Qdrant upsert
- **D-09:** Idempotency: upsert by neo4j_id, re-runs produce no duplicates
- **D-10:** 50 TCM synonym pairs extracted from Neo4j existing nodes, LLM-assisted generation, user review
- **D-11:** Synonym data stored as tests/fixtures/tcm_synonyms.json
- **D-12:** Benchmark as pytest regression test (not standalone eval script), auto-detects regression on model change
- **D-13:** Pass threshold: cosine similarity > 0.75, 40/50 pairs pass to qualify

### Claude's Discretion
- Qdrant distance metric choice (cosine vs dot product)
- Embedding batch size optimization
- Specific synonym pair content (generated from Neo4j then reviewed)
- docker-compose Qdrant configuration details (ports, storage path)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within Phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| RETR-01 | Qdrant vector store deployment (Docker), TCM drug/ingredient/symptom node vectorization and indexing | Qdrant Docker config, collection creation API, embedding pipeline architecture, upsert patterns |
| RETR-02 | Embedding model validation, TCM synonym pair recall with cosine > 0.75 | bge-large-zh-v1.5 model specs, query instruction format, benchmark test architecture, similarity computation |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| qdrant-client | 1.17.1 | Qdrant Python SDK for collection management, upsert, search | Official SDK, verified on PyPI 2026-04-02 |
| sentence-transformers | 5.3.0 | Load and run bge-large-zh-v1.5 embedding model | De facto standard for local embedding models, verified on PyPI 2026-04-02 |
| torch | >=2.10.0 | PyTorch backend for GPU inference | Required by sentence-transformers, CUDA support for RTX 4060 |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| neo4j | 6.1.0 (already installed) | Read nodes from Neo4j for embedding | Data extraction step in pipeline |
| numpy | 2.4.3 (already installed) | Vector operations, cosine similarity computation | Benchmark test calculations |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| sentence-transformers | FlagEmbedding (from BAAI directly) | FlagEmbedding is lighter but sentence-transformers has broader community, better docs, handles batching automatically |
| Cosine distance | Dot Product | Mathematically equivalent for normalized vectors; Cosine is safer default as Qdrant handles normalization internally |

**Installation:**
```bash
cd backend
uv add qdrant-client sentence-transformers
# torch with CUDA must be installed separately via PyTorch index
uv add torch --index-url https://download.pytorch.org/whl/cu128
```

**Note on torch installation:** torch is NOT currently in the backend venv. It must be installed with CUDA support. The RTX 4060 Laptop GPU supports CUDA 12.x. Use the cu128 wheel index for torch >=2.10.0. torch is large (~2.5GB) and should be installed before sentence-transformers to ensure GPU support.

**Version verification:** qdrant-client 1.17.1 and sentence-transformers 5.3.0 confirmed via `pip index versions` on 2026-04-02. torch 2.10.0+ available.

## Architecture Patterns

### Recommended Project Structure
```
backend/
├── app/
│   ├── core/
│   │   └── config.py          # Add QDRANT_HOST, QDRANT_PORT fields
│   └── services/
│       ├── graph_service.py   # Existing -- read Neo4j nodes for embedding
│       └── vector_service.py  # NEW -- Qdrant client, embed & search operations
├── scripts/
│   └── embed_to_qdrant.py     # NEW -- standalone data pipeline script
└── tests/
    ├── fixtures/
    │   └── tcm_synonyms.json  # NEW -- 50 synonym pairs for benchmark
    └── test_embedding_benchmark.py  # NEW -- pytest benchmark test
```

### Pattern 1: Embedding Service (vector_service.py)
**What:** Singleton service wrapping Qdrant client and SentenceTransformer model, providing embed/search/upsert methods.
**When to use:** All vector operations (indexing, querying) go through this service.
**Example:**
```python
# Source: qdrant-client docs + sentence-transformers docs
import logging
from typing import Optional

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

from app.core.config import settings

logger = logging.getLogger(__name__)

# BGE query instruction prefix for retrieval tasks
BGE_QUERY_PREFIX = "为这个句子生成表示以用于检索相关文章："

# Collection configurations
COLLECTIONS = {
    "tcm_drugs": {"description": "Drug node embeddings"},
    "tcm_ingredients": {"description": "Ingredient node embeddings"},
    "tcm_symptoms": {"description": "Symptom node embeddings"},
}


class VectorService:
    def __init__(self) -> None:
        self.client = QdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT,
        )
        self.model = SentenceTransformer(
            "BAAI/bge-large-zh-v1.5",
            device="cuda",
        )
        # Use FP16 for reduced VRAM usage
        self.model.half()

    def ensure_collections(self) -> None:
        """Create collections if they do not exist (idempotent)."""
        for name in COLLECTIONS:
            if not self.client.collection_exists(name):
                self.client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(
                        size=1024,
                        distance=Distance.COSINE,
                    ),
                )
                logger.info("Created collection", extra={"collection": name})

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed texts without query prefix (for indexing documents)."""
        embeddings = self.model.encode(
            texts,
            batch_size=16,
            show_progress_bar=True,
            normalize_embeddings=True,
        )
        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        """Embed a query with BGE instruction prefix (for search)."""
        text = BGE_QUERY_PREFIX + query
        embedding = self.model.encode(
            text,
            normalize_embeddings=True,
        )
        return embedding.tolist()

    def upsert_points(
        self,
        collection_name: str,
        ids: list[int],
        vectors: list[list[float]],
        payloads: list[dict],
    ) -> None:
        """Upsert points into collection. Same ID = update, not duplicate."""
        points = [
            PointStruct(id=point_id, vector=vector, payload=payload)
            for point_id, vector, payload in zip(ids, vectors, payloads)
        ]
        self.client.upsert(
            collection_name=collection_name,
            points=points,
        )

    def search(
        self,
        collection_name: str,
        query: str,
        limit: int = 10,
    ) -> list[dict]:
        """Search collection with query (auto-applies BGE prefix)."""
        query_vector = self.embed_query(query)
        results = self.client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=limit,
        )
        return [
            {
                "id": hit.id,
                "score": hit.score,
                "payload": hit.payload,
            }
            for hit in results
        ]

    def close(self) -> None:
        self.client.close()
```

### Pattern 2: Data Pipeline Script (embed_to_qdrant.py)
**What:** Standalone CLI script that reads Neo4j nodes, generates embeddings, upserts to Qdrant.
**When to use:** Initial data load and periodic re-sync.
**Example:**
```python
# Source: existing sync_mysql_to_neo4j.py pattern + qdrant-client docs
import logging
import sys

from neo4j import GraphDatabase

from app.core.config import settings
from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)

BATCH_SIZE = 100  # Qdrant upsert batch size


def fetch_drug_nodes(driver) -> list[dict]:
    """Fetch all Drug nodes from Neo4j with their properties."""
    query = """
    MATCH (d:Drug)
    OPTIONAL MATCH (d)-[:CONTAINS]->(i:Ingredient)
    OPTIONAL MATCH (d)-[:TREATS]->(s:Symptom)
    RETURN id(d) AS neo4j_id, d.name AS name,
           collect(DISTINCT i.name) AS ingredients,
           collect(DISTINCT s.name) AS symptoms
    """
    with driver.session() as session:
        results = session.run(query)
        return [dict(record) for record in results]


def fetch_ingredient_nodes(driver) -> list[dict]:
    """Fetch all Ingredient nodes from Neo4j."""
    query = """
    MATCH (i:Ingredient)
    RETURN id(i) AS neo4j_id, i.name AS name
    """
    with driver.session() as session:
        results = session.run(query)
        return [dict(record) for record in results]


def fetch_symptom_nodes(driver) -> list[dict]:
    """Fetch all Symptom nodes from Neo4j."""
    query = """
    MATCH (s:Symptom)
    RETURN id(s) AS neo4j_id, s.name AS name
    """
    with driver.session() as session:
        results = session.run(query)
        return [dict(record) for record in results]


def build_drug_text(node: dict) -> str:
    """Build embedding text for a drug node."""
    parts = [node["name"]]
    if node.get("ingredients"):
        parts.append("成分：" + "、".join(node["ingredients"]))
    if node.get("symptoms"):
        parts.append("主治：" + "、".join(node["symptoms"]))
    return " ".join(parts)


def embed_and_upsert(
    vector_service: VectorService,
    collection_name: str,
    nodes: list[dict],
    text_builder,
) -> int:
    """Embed nodes and upsert to Qdrant in batches. Returns count."""
    total = 0
    for i in range(0, len(nodes), BATCH_SIZE):
        batch = nodes[i : i + BATCH_SIZE]
        texts = [text_builder(node) for node in batch]
        ids = [node["neo4j_id"] for node in batch]
        payloads = [
            {"name": node["name"], "neo4j_id": node["neo4j_id"]}
            for node in batch
        ]
        vectors = vector_service.embed_texts(texts)
        vector_service.upsert_points(collection_name, ids, vectors, payloads)
        total += len(batch)
        logger.info(
            "Upserted batch",
            extra={"collection": collection_name, "count": total},
        )
    return total
```

### Pattern 3: Settings Extension
**What:** Add Qdrant configuration fields to existing Settings class.
**When to use:** config.py modification.
**Example:**
```python
# Add to existing Settings class in backend/app/core/config.py
class Settings(BaseSettings):
    # ... existing fields ...

    # Qdrant configuration
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333

    # Embedding model configuration
    EMBEDDING_MODEL: str = "BAAI/bge-large-zh-v1.5"
    EMBEDDING_DEVICE: str = "cuda"  # cuda | cpu
    EMBEDDING_BATCH_SIZE: int = 16
```

### Pattern 4: Docker Compose Extension
**What:** Add Qdrant service to existing docker-compose.yml.
**When to use:** Infrastructure setup.
**Example:**
```yaml
# Add to existing docker-compose.yml alongside neo4j service
  qdrant:
    image: qdrant/qdrant:v1.17.1
    container_name: tcm_qdrant
    restart: unless-stopped
    ports:
      - "6333:6333"    # REST API
      - "6334:6334"    # gRPC API
    volumes:
      - ./qdrant_data:/qdrant/storage
```

### Anti-Patterns to Avoid
- **Using `recreate_collection` for idempotency:** This is destructive -- it deletes all existing data. Use `collection_exists` + `create_collection` guard instead.
- **Adding query prefix to document embeddings:** BGE query instruction prefix (`为这个句子生成表示以用于检索相关文章：`) is for queries ONLY, never for documents being indexed.
- **Loading model on every request:** SentenceTransformer is ~1.3GB. Load once at service init, not per-request.
- **Ignoring FP16:** Default FP32 uses ~1.2GB VRAM. FP16 halves this to ~621MB with negligible quality loss.
- **Using default batch_size=32:** For bge-large (326M params), batch_size 8-16 is safer on 8GB VRAM to avoid OOM.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Cosine similarity computation | Manual numpy dot product | `sentence_transformers.util.cos_sim()` or `numpy.dot` on normalized vectors | Handles batching, numerical stability |
| Vector normalization | Manual L2 norm | `model.encode(..., normalize_embeddings=True)` | Built into sentence-transformers, avoids division-by-zero edge cases |
| Qdrant batch upload | Manual chunking loop | `client.upsert()` with PointStruct list | Client handles serialization, error recovery |
| Model download/caching | Manual wget from HuggingFace | `SentenceTransformer("BAAI/bge-large-zh-v1.5")` | Auto-downloads, caches in ~/.cache/huggingface |

**Key insight:** sentence-transformers handles all embedding complexity (tokenization, padding, pooling, normalization). Qdrant handles all vector storage complexity (indexing, sharding, persistence). The application code only needs to glue these together.

## Common Pitfalls

### Pitfall 1: Neo4j `id()` Instability Across Restarts
**What goes wrong:** Neo4j internal node IDs (`id(n)`) are not stable -- they can change after database restarts or compaction.
**Why it happens:** Neo4j reuses internal IDs of deleted nodes.
**How to avoid:** Use a deterministic ID scheme for Qdrant points. Options: (a) hash the node name to generate a stable integer ID, or (b) use `elementId(n)` (Neo4j 5.x stable ID) and convert to integer hash. Recommendation: use a hash of `(label, name)` tuple since node names are unique within their label in this dataset.
**Warning signs:** After Neo4j restart, upsert creates duplicate vectors instead of updating.

### Pitfall 2: BGE Query Prefix Mismatch
**What goes wrong:** Search returns low similarity scores even for exact matches.
**Why it happens:** Documents were indexed WITH the query prefix, or queries were sent WITHOUT it.
**How to avoid:** Strict convention: `embed_texts()` for documents (no prefix), `embed_query()` for queries (with prefix). For the synonym benchmark, since we are comparing term-to-term similarity (symmetric), do NOT use the prefix -- encode both terms as plain text.
**Warning signs:** Benchmark scores all below 0.5.

### Pitfall 3: VRAM OOM During Batch Embedding
**What goes wrong:** Python process crashes with CUDA out-of-memory.
**Why it happens:** batch_size too large, or FP32 used instead of FP16.
**How to avoid:** Use `model.half()` for FP16, start with batch_size=8, increase to 16 if stable. On RTX 4060 8GB: FP16 model (~621MB) + batch_size=16 with max_seq_len=512 uses ~2-3GB total, well within limits.
**Warning signs:** `torch.cuda.OutOfMemoryError` during `model.encode()`.

### Pitfall 4: Empty Neo4j Nodes Produce Empty Embeddings
**What goes wrong:** Ingredient or Symptom nodes with empty/null names produce meaningless vectors.
**Why it happens:** Data quality issues from original CSV import.
**How to avoid:** Filter out nodes where `name` is null or empty string before embedding. Log skipped nodes.
**Warning signs:** Qdrant collection has more points than expected, search returns nonsensical results.

### Pitfall 5: torch CUDA Version Mismatch
**What goes wrong:** `sentence-transformers` falls back to CPU silently, making embedding 10-50x slower.
**Why it happens:** torch installed without CUDA support, or CUDA toolkit version doesn't match torch build.
**How to avoid:** Install torch explicitly from PyTorch wheel index with CUDA 12.x. After install, verify: `python -c "import torch; print(torch.cuda.is_available())"` must return `True`. GPU is RTX 4060 with driver 591.74 (CUDA 12.x compatible).
**Warning signs:** Embedding takes minutes instead of seconds. GPU utilization at 0% during encoding.

### Pitfall 6: docker-compose Version Syntax
**What goes wrong:** `docker-compose up` fails with syntax errors.
**Why it happens:** Existing docker-compose.yml uses `version: '3.8'` which is deprecated in Docker Compose V2 (v5.x installed). Adding new services may trigger warnings.
**How to avoid:** Remove the `version: '3.8'` line (it's ignored by Compose V2 anyway) or leave it and ignore the deprecation warning. Both work. The key is to add the qdrant service at the correct indentation level under `services:`.
**Warning signs:** `docker compose up` prints deprecation warning but still works.

### Pitfall 7: Synonym Benchmark Measures Wrong Thing
**What goes wrong:** Benchmark passes but real search quality is poor.
**Why it happens:** Using query prefix for both terms in synonym pair (symmetric comparison should NOT use prefix). Or measuring L2 distance instead of cosine.
**How to avoid:** In the benchmark test, encode both terms as plain documents (no query prefix). Use `cos_sim()` or manual cosine on normalized vectors. The benchmark validates the model's semantic understanding, not the retrieval pipeline.
**Warning signs:** All 50 pairs pass but actual drug search returns irrelevant results.

## Code Examples

### Creating Qdrant Collections (Idempotent)
```python
# Source: qdrant-client 1.17.1 docs
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

client = QdrantClient(host="localhost", port=6333)

collections = ["tcm_drugs", "tcm_ingredients", "tcm_symptoms"]

for name in collections:
    if not client.collection_exists(name):
        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(
                size=1024,  # bge-large-zh-v1.5 dimension
                distance=Distance.COSINE,
            ),
        )
```

### Loading bge-large-zh-v1.5 with GPU + FP16
```python
# Source: sentence-transformers 5.3.0 docs + HuggingFace model card
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("BAAI/bge-large-zh-v1.5", device="cuda")
model.half()  # FP16: ~621MB VRAM instead of ~1.2GB

# Encode documents (NO prefix)
doc_embeddings = model.encode(
    ["人参", "黄芪", "当归"],
    batch_size=16,
    normalize_embeddings=True,
)

# Encode query (WITH prefix for retrieval)
query_prefix = "为这个句子生成表示以用于检索相关文章："
query_embedding = model.encode(
    query_prefix + "补气的中药",
    normalize_embeddings=True,
)
```

### Idempotent Upsert with neo4j_id
```python
# Source: qdrant-client 1.17.1 docs
from qdrant_client.models import PointStruct

# Use deterministic ID from node name hash (stable across Neo4j restarts)
import hashlib

def stable_point_id(label: str, name: str) -> int:
    """Generate stable integer ID from label+name hash."""
    hash_hex = hashlib.md5(f"{label}:{name}".encode()).hexdigest()
    # Use first 16 hex chars (64 bits) as positive integer
    return int(hash_hex[:16], 16)

points = [
    PointStruct(
        id=stable_point_id("Drug", "人参"),
        vector=embedding.tolist(),
        payload={"name": "人参", "neo4j_id": 42, "type": "Drug"},
    )
]

# upsert is idempotent: same id = update, not duplicate
client.upsert(collection_name="tcm_drugs", points=points)
```

### Synonym Benchmark Test Structure
```python
# Source: pytest conventions + sentence-transformers cosine similarity
# File: tests/test_embedding_benchmark.py
import json
from pathlib import Path

import numpy as np
import pytest
from sentence_transformers import SentenceTransformer


@pytest.fixture(scope="module")
def embedding_model():
    """Load model once for all tests in module."""
    model = SentenceTransformer("BAAI/bge-large-zh-v1.5", device="cuda")
    model.half()
    return model


@pytest.fixture(scope="module")
def synonym_pairs():
    """Load TCM synonym test pairs."""
    fixture_path = Path(__file__).parent / "fixtures" / "tcm_synonyms.json"
    with open(fixture_path, encoding="utf-8") as f:
        return json.load(f)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two vectors."""
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def test_synonym_pairs_above_threshold(embedding_model, synonym_pairs):
    """At least 40 of 50 TCM synonym pairs must have cosine > 0.75."""
    passed = 0
    failed_pairs = []

    for pair in synonym_pairs:
        term1, term2 = pair["term1"], pair["term2"]
        # Encode as documents (no query prefix) for symmetric comparison
        emb1 = embedding_model.encode(term1, normalize_embeddings=True)
        emb2 = embedding_model.encode(term2, normalize_embeddings=True)
        sim = cosine_similarity(emb1, emb2)

        if sim > 0.75:
            passed += 1
        else:
            failed_pairs.append({"term1": term1, "term2": term2, "similarity": sim})

    assert passed >= 40, (
        f"Only {passed}/50 pairs passed (need 40). "
        f"Failed pairs: {failed_pairs}"
    )
```

### TCM Synonym Fixture Format
```json
[
  {"term1": "人参", "term2": "别直参", "category": "drug_alias"},
  {"term1": "山药", "term2": "薯蓣", "category": "drug_alias"},
  {"term1": "黄芪", "term2": "北芪", "category": "drug_alias"},
  {"term1": "当归", "term2": "秦归", "category": "drug_alias"},
  {"term1": "头痛", "term2": "头疼", "category": "symptom_alias"},
  {"term1": "甘草", "term2": "国老", "category": "drug_alias"}
]
```

### Fetching All Node Names from Neo4j (for synonym generation)
```python
# Query to get all unique node names for synonym pair generation
queries = {
    "drugs": "MATCH (d:Drug) RETURN d.name AS name ORDER BY name",
    "ingredients": "MATCH (i:Ingredient) RETURN i.name AS name ORDER BY name",
    "symptoms": "MATCH (s:Symptom) RETURN s.name AS name ORDER BY name",
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| sentence-transformers 2.x `model.encode()` | sentence-transformers 5.x with `encode_query()`/`encode_document()` helpers | 2025 (v5.0) | Can use prompt_name or new helper methods; manual prefix still works |
| qdrant-client `recreate_collection` | `collection_exists` + `create_collection` guard | Always | `recreate_collection` is destructive; guard pattern is safe |
| BGE v1.0 required query prefix | BGE v1.5 improved without-prefix performance | 2024 | v1.5 works reasonably without prefix, but prefix still recommended for retrieval |

**Deprecated/outdated:**
- `qdrant-client` `recreate_collection()`: Still exists but destructive. Prefer existence check.
- `sentence-transformers` `encode_multi_process()`: Deprecated in v5.x. Use standard `encode()` with device/pool args.

## Open Questions

1. **Synonym pair content -- how many exist in Neo4j?**
   - What we know: Neo4j has Drug, Ingredient, Symptom nodes with `name` property. CONTEXT.md gives 4 example pairs.
   - What's unclear: How many nodes total exist in Neo4j. Do we have enough diversity for 50 pairs across all 3 categories?
   - Recommendation: Query Neo4j for node counts first. If < 50 drugs, include ingredient and symptom synonyms too. LLM can generate alternative names for common TCM terms. User reviews final list.

2. **FP16 compatibility with sentence-transformers 5.3.0**
   - What we know: `model.half()` worked in older versions. v5.x may have new dtype parameter in constructor.
   - What's unclear: Whether `SentenceTransformer(..., model_kwargs={"torch_dtype": "float16"})` is the preferred v5.x approach.
   - Recommendation: Try `model.half()` first (universal). If issues, use constructor kwarg. Both achieve same result.

3. **Stable point IDs from Neo4j**
   - What we know: `id(n)` is unstable. `elementId(n)` returns a string like `4:xxx:123`.
   - What's unclear: Whether hash-based IDs from node names could collide for very similar names.
   - Recommendation: Use MD5 hash of `"label:name"` truncated to 64-bit integer. Collision probability is negligible for ~1000 nodes. Alternative: use string-based Qdrant point IDs (UUID) with `str(uuid5(NAMESPACE, f"{label}:{name}"))`.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker | Qdrant container | Yes | 29.3.0 | -- |
| Docker Compose | Container orchestration | Yes | 5.1.0 | -- |
| NVIDIA GPU | Accelerated embedding | Yes | RTX 4060 Laptop 8GB, driver 591.74 | CPU fallback (10-50x slower) |
| Python venv | Backend runtime | Yes | 3.11+ | -- |
| Neo4j container | Source data | Yes (existing) | 5.15.0 | -- |
| torch (CUDA) | GPU inference backend | Not in venv | Need >=2.10.0+cu128 | Install required |
| sentence-transformers | Embedding model | Not installed | Need 5.3.0 | Install required |
| qdrant-client | Qdrant SDK | Not installed | Need 1.17.1 | Install required |

**Missing dependencies with no fallback:**
- torch (CUDA), sentence-transformers, qdrant-client must be installed via `uv add`

**Missing dependencies with fallback:**
- None -- all dependencies can be installed

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.0+ with pytest-asyncio |
| Config file | backend/pyproject.toml `[tool.pytest.ini_options]` |
| Quick run command | `cd backend && python -m pytest tests/test_embedding_benchmark.py -v` |
| Full suite command | `cd backend && python -m pytest tests/ -v` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| RETR-01 | Qdrant collections created, nodes embedded and indexed | integration | `pytest tests/test_embedding_benchmark.py::test_qdrant_collections_exist -x` | Wave 0 |
| RETR-01 | Re-run pipeline produces no duplicate vectors | integration | `pytest tests/test_embedding_benchmark.py::test_idempotent_upsert -x` | Wave 0 |
| RETR-02 | 40/50 synonym pairs have cosine > 0.75 | unit (GPU) | `pytest tests/test_embedding_benchmark.py::test_synonym_pairs_above_threshold -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_embedding_benchmark.py -v`
- **Per wave merge:** `cd backend && python -m pytest tests/ -v`
- **Phase gate:** Full suite green before verification

### Wave 0 Gaps
- [ ] `tests/test_embedding_benchmark.py` -- covers RETR-01, RETR-02
- [ ] `tests/fixtures/tcm_synonyms.json` -- 50 TCM synonym pairs
- [ ] Install: `uv add qdrant-client sentence-transformers torch`

## Project Constraints (from CLAUDE.md)

- **Package management:** uv + pyproject.toml (not requirements.txt)
- **Type annotations:** All function signatures must have type hints, no `Any`
- **Error handling:** Specific exceptions, no bare `except: pass`
- **Logging:** Use structured logging with `extra={}` fields (Phase 1 established pattern)
- **Imports:** Grouped by stdlib / third-party / local, at top of file
- **Functions:** Max 40 lines, single responsibility
- **Async:** Use asyncio, no sync blocking in async context
- **Comments:** In English for code comments
- **Testing:** pytest, `tests/` directory, `test_<module>.py` naming
- **Security:** No hardcoded secrets (Qdrant password if needed goes in .env)
- **Git:** Atomic commits, conventional commit format, no auto-push

## Sources

### Primary (HIGH confidence)
- PyPI registry -- qdrant-client 1.17.1, sentence-transformers 5.3.0 (verified 2026-04-02)
- HuggingFace model card -- BAAI/bge-large-zh-v1.5: 1024 dim, 326M params, query prefix
- Qdrant official docs -- Docker deployment, collection creation, upsert API, Distance.COSINE
- nvidia-smi output -- RTX 4060 Laptop 8GB VRAM, driver 591.74

### Secondary (MEDIUM confidence)
- Qdrant Docker Compose examples -- persistent volume at `/qdrant/storage`, ports 6333/6334
- sentence-transformers v5.x docs -- prompt_name parameter, encode_query/encode_document helpers
- BGE model usage notes -- query prefix optional in v1.5 but recommended for retrieval

### Tertiary (LOW confidence)
- VRAM estimates for batch embedding (FP16 + batch_size=16) -- ~2-3GB total, based on model size + general heuristics, needs runtime verification
- Optimal Qdrant upsert batch size 100-256 -- community recommendation, should be verified for this dataset size

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all versions verified on PyPI, GPU hardware confirmed
- Architecture: HIGH -- patterns derived from official docs and existing codebase conventions
- Pitfalls: HIGH -- based on verified technical constraints (Neo4j ID instability, BGE prefix rules, VRAM limits)
- Benchmark: MEDIUM -- 40/50 threshold achievability depends on actual TCM term coverage in model training data

**Research date:** 2026-04-02
**Valid until:** 2026-05-02 (30 days -- stack is stable, no major releases expected)
