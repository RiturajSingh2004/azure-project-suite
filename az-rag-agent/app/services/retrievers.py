from __future__ import annotations

import math
import re
import time
from abc import ABC, abstractmethod
from collections import Counter

import numpy as np

from app.config import Settings
from app.schemas import CorpusChunk, RetrievalMode, RetrievedHit, RetrieveResponse
from app.services.corpus import get_corpus_chunks
from app.services.embeddings import BaseEmbedder, get_embedder

TOKEN_RE = re.compile(r"[a-z0-9_.-]+")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for", "from", "how",
    "in", "is", "it", "of", "on", "or", "should", "that", "the", "to", "what", "when",
    "where", "which", "why", "with", "we", "our", "can", "vs",
}


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if len(t) > 1 and t not in STOPWORDS]


def rrf_fuse(ranked_lists: list[list[str]], k: int = 60) -> dict[str, float]:
    scores: dict[str, float] = {}
    for ranking in ranked_lists:
        for rank_idx, item_id in enumerate(ranking, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank_idx)
    return scores


class BaseRetriever(ABC):
    backend_name: str

    @abstractmethod
    def retrieve(
        self,
        query: str,
        *,
        mode: RetrievalMode = "hybrid_rrf",
        top_k: int = 5,
        category_filter: str | None = None,
    ) -> RetrieveResponse:
        raise NotImplementedError

    @abstractmethod
    def health_check(self) -> tuple[bool, str]:
        raise NotImplementedError


class LocalDualRetriever(BaseRetriever):
    """In-memory Cosine Vector + BM25Okapi + RRF retriever for zero-cost CI & local testing."""

    backend_name = "local"

    def __init__(self, embedder: BaseEmbedder, chunks: list[CorpusChunk] | None = None) -> None:
        self.embedder = embedder
        self.chunks = chunks or get_corpus_chunks()
        self._chunk_by_id = {c.chunk_id: c for c in self.chunks}
        texts = [f"{c.title}\n{c.content}" for c in self.chunks]
        self._matrix = np.asarray(self.embedder.embed_texts(texts), dtype=np.float32)

        # Precompute BM25Okapi statistics
        self._doc_tokens = [tokenize(f"{c.title} {' '.join(c.tags)} {c.content}") for c in self.chunks]
        self._doc_tfs = [Counter(toks) for toks in self._doc_tokens]
        self._doc_lens = [len(toks) for toks in self._doc_tokens]
        self._avgdl = sum(self._doc_lens) / max(len(self._doc_lens), 1)
        df: Counter[str] = Counter()
        for tf in self._doc_tfs:
            for term in tf:
                df[term] += 1
        n_docs = len(self.chunks)
        self._idf = {
            term: math.log(1.0 + (n_docs - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def _vector_scores(self, query: str, allowed_indices: list[int]) -> list[tuple[str, float]]:
        q_vec = np.asarray(self.embedder.embed_query(query), dtype=np.float32)
        sub_mat = self._matrix[allowed_indices]
        sims = sub_mat @ q_vec
        paired = [(self.chunks[idx].chunk_id, float(sims[pos])) for pos, idx in enumerate(allowed_indices)]
        paired.sort(key=lambda x: x[1], reverse=True)
        return paired

    def _bm25_scores(self, query: str, allowed_indices: list[int], k1: float = 1.5, b: float = 0.75) -> list[tuple[str, float]]:
        q_terms = tokenize(query)
        scored: list[tuple[str, float]] = []
        for idx in allowed_indices:
            tf = self._doc_tfs[idx]
            dl = self._doc_lens[idx]
            score = 0.0
            for term in q_terms:
                f = tf.get(term, 0)
                if f == 0:
                    continue
                idf = self._idf.get(term, 0.0)
                score += idf * (f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * dl / max(self._avgdl, 1.0)))
            scored.append((self.chunks[idx].chunk_id, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    def retrieve(
        self,
        query: str,
        *,
        mode: RetrievalMode = "hybrid_rrf",
        top_k: int = 5,
        category_filter: str | None = None,
    ) -> RetrieveResponse:
        t0 = time.perf_counter()
        allowed = [
            i for i, c in enumerate(self.chunks)
            if category_filter is None or c.category == category_filter
        ]
        if not allowed:
            return RetrieveResponse(
                query=query, backend=self.backend_name, mode=mode, latency_ms=0.0, hits=[]
            )

        if mode == "vector":
            ranked = self._vector_scores(query, allowed)[:top_k]
        elif mode == "bm25":
            ranked = self._bm25_scores(query, allowed)[:top_k]
        else:
            vec_ids = [cid for cid, _ in self._vector_scores(query, allowed)[: max(top_k * 4, 20)]]
            bm_ranked = self._bm25_scores(query, allowed)
            bm_ids = [cid for cid, sc in bm_ranked if sc > 0][: max(top_k * 4, 20)]
            fused = rrf_fuse([vec_ids, bm_ids] if bm_ids else [vec_ids], k=60)
            ranked = sorted(fused.items(), key=lambda x: x[1], reverse=True)[:top_k]

        hits = [
            RetrievedHit(
                chunk_id=cid,
                title=self._chunk_by_id[cid].title,
                category=self._chunk_by_id[cid].category,
                source_doc=self._chunk_by_id[cid].source_doc,
                content=self._chunk_by_id[cid].content,
                score=round(score, 6),
                rank=rank_idx,
            )
            for rank_idx, (cid, score) in enumerate(ranked, start=1)
        ]
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return RetrieveResponse(
            query=query,
            backend=self.backend_name,
            mode=mode,
            latency_ms=elapsed_ms,
            ru_charge=None,
            hits=hits,
        )

    def health_check(self) -> tuple[bool, str]:
        return True, f"local_dual_ready(chunks={len(self.chunks)})"


class AzureSearchRetriever(BaseRetriever):
    """Live Azure AI Search Free (F0, 50 MB cap) retriever: HNSW vector + BM25 + native RRF."""

    backend_name = "azure_search"

    def __init__(self, settings: Settings, embedder: BaseEmbedder) -> None:
        from azure.core.credentials import AzureKeyCredential
        from azure.identity import DefaultAzureCredential
        from azure.search.documents import SearchClient
        from azure.search.documents.indexes import SearchIndexClient

        if not settings.azure_search_endpoint:
            raise ValueError("AZURE_SEARCH_ENDPOINT is required for azure_search backend")
        self.settings = settings
        self.embedder = embedder
        cred = (
            AzureKeyCredential(settings.azure_search_api_key)
            if settings.azure_search_api_key
            else DefaultAzureCredential()
        )
        self.index_client = SearchIndexClient(endpoint=settings.azure_search_endpoint, credential=cred)
        self.search_client = SearchClient(
            endpoint=settings.azure_search_endpoint,
            index_name=settings.azure_search_index,
            credential=cred,
        )

    def ensure_index_and_upload(self, chunks: list[CorpusChunk]) -> int:
        from azure.search.documents.indexes.models import (
            HnswAlgorithmConfiguration,
            HnswParameters,
            SearchableField,
            SearchField,
            SearchFieldDataType,
            SearchIndex,
            SimpleField,
            VectorSearch,
            VectorSearchAlgorithmMetric,
            VectorSearchProfile,
        )

        fields = [
            SimpleField(name="chunk_id", type=SearchFieldDataType.String, key=True, filterable=True),
            SimpleField(name="doc_id", type=SearchFieldDataType.String, filterable=True),
            SearchableField(name="title", type=SearchFieldDataType.String, analyzer_name="en.lucene"),
            SimpleField(name="category", type=SearchFieldDataType.String, filterable=True, facetable=True),
            SimpleField(name="source_doc", type=SearchFieldDataType.String, filterable=True),
            SearchField(
                name="tags",
                type=SearchFieldDataType.Collection(SearchFieldDataType.String),
                searchable=True,
                filterable=True,
            ),
            SearchableField(name="content", type=SearchFieldDataType.String, analyzer_name="en.lucene"),
            SearchField(
                name="embedding",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                searchable=True,
                vector_search_dimensions=self.embedder.dim,
                vector_search_profile_name="hnsw-cosine-profile",
            ),
        ]
        vector_search = VectorSearch(
            algorithms=[
                HnswAlgorithmConfiguration(
                    name="hnsw-cosine",
                    parameters=HnswParameters(
                        m=4,
                        ef_construction=400,
                        ef_search=500,
                        metric=VectorSearchAlgorithmMetric.COSINE,
                    ),
                )
            ],
            profiles=[
                VectorSearchProfile(
                    name="hnsw-cosine-profile",
                    algorithm_configuration_name="hnsw-cosine",
                )
            ],
        )
        index = SearchIndex(name=self.settings.azure_search_index, fields=fields, vector_search=vector_search)
        try:
            self.index_client.delete_index(self.settings.azure_search_index)
        except Exception:
            pass
        self.index_client.create_or_update_index(index)

        texts = [f"{c.title}\n{c.content}" for c in chunks]
        embeddings = self.embedder.embed_texts(texts)
        docs = []
        for chunk, vec in zip(chunks, embeddings, strict=True):
            doc = chunk.model_dump()
            doc["embedding"] = vec
            docs.append(doc)
        res = self.search_client.upload_documents(documents=docs)
        return sum(1 for r in res if r.succeeded)

    def retrieve(
        self,
        query: str,
        *,
        mode: RetrievalMode = "hybrid_rrf",
        top_k: int = 5,
        category_filter: str | None = None,
    ) -> RetrieveResponse:
        from azure.search.documents.models import VectorizedQuery

        t0 = time.perf_counter()
        odata_filter = f"category eq '{category_filter}'" if category_filter else None
        select_fields = ["chunk_id", "title", "category", "source_doc", "content"]

        kwargs: dict = {
            "select": select_fields,
            "top": top_k,
            "filter": odata_filter,
        }
        if mode == "vector":
            q_vec = self.embedder.embed_query(query)
            kwargs["search_text"] = None
            kwargs["vector_queries"] = [
                VectorizedQuery(vector=q_vec, k_nearest_neighbors=max(top_k * 2, 10), fields="embedding")
            ]
        elif mode == "bm25":
            kwargs["search_text"] = query
        else:
            q_vec = self.embedder.embed_query(query)
            kwargs["search_text"] = query
            kwargs["vector_queries"] = [
                VectorizedQuery(vector=q_vec, k_nearest_neighbors=max(top_k * 2, 10), fields="embedding")
            ]

        results = list(self.search_client.search(**kwargs))
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        hits = [
            RetrievedHit(
                chunk_id=r["chunk_id"],
                title=r["title"],
                category=r["category"],
                source_doc=r["source_doc"],
                content=r["content"],
                score=round(float(r.get("@search.score", 0.0)), 6),
                rank=idx,
            )
            for idx, r in enumerate(results, start=1)
        ]
        return RetrieveResponse(
            query=query,
            backend=self.backend_name,
            mode=mode,
            latency_ms=elapsed_ms,
            ru_charge=None,
            hits=hits,
        )

    def health_check(self) -> tuple[bool, str]:
        try:
            cnt = self.search_client.get_document_count()
            return True, f"azure_search_ready(index={self.settings.azure_search_index}, docs={cnt})"
        except Exception as exc:
            return False, f"azure_search_error:{exc}"


class CosmosDiskANNRetriever(BaseRetriever):
    """Live Azure Cosmos DB NoSQL Free (1,000 RU/s, 25 GB) retriever: DiskANN + FullTextScore BM25 + RRF."""

    backend_name = "cosmos_diskann"

    def __init__(self, settings: Settings, embedder: BaseEmbedder) -> None:
        from azure.cosmos import CosmosClient
        from azure.identity import DefaultAzureCredential

        if not settings.azure_cosmos_endpoint:
            raise ValueError("AZURE_COSMOS_ENDPOINT is required for cosmos_diskann backend")
        self.settings = settings
        self.embedder = embedder
        cred = settings.azure_cosmos_key if settings.azure_cosmos_key else DefaultAzureCredential()
        self.client = CosmosClient(url=settings.azure_cosmos_endpoint, credential=cred)
        self.db = self.client.get_database_client(settings.azure_cosmos_database)
        self.container = self.db.get_container_client(settings.azure_cosmos_container)

    def ensure_container_and_upload(self, chunks: list[CorpusChunk], offer_throughput: int = 400) -> int:
        from azure.cosmos import PartitionKey

        # Hard guardrail: never exceed 1,000 RU/s lifetime free allowance
        if offer_throughput > 1000:
            raise ValueError("Refusing to provision > 1000 RU/s on Cosmos DB Free Tier")

        db = self.client.create_database_if_not_exists(id=self.settings.azure_cosmos_database)
        indexing_policy = {
            "indexingMode": "consistent",
            "automatic": True,
            "includedPaths": [{"path": "/*"}],
            "excludedPaths": [
                {"path": '/"_etag"/?'},
                {"path": "/embedding/*"},
            ],
            "vectorIndexes": [{"path": "/embedding", "type": "diskANN"}],
            "fullTextIndexes": [{"path": "/content"}, {"path": "/title"}],
        }
        vector_embedding_policy = {
            "vectorEmbeddings": [
                {
                    "path": "/embedding",
                    "dataType": "float32",
                    "distanceFunction": "cosine",
                    "dimensions": self.embedder.dim,
                }
            ]
        }
        full_text_policy = {
            "defaultLanguage": "en-US",
            "fullTextPaths": [
                {"path": "/content", "language": "en-US"},
                {"path": "/title", "language": "en-US"},
            ],
        }
        container = db.create_container_if_not_exists(
            id=self.settings.azure_cosmos_container,
            partition_key=PartitionKey(path="/category"),
            offer_throughput=offer_throughput,
            indexing_policy=indexing_policy,
            vector_embedding_policy=vector_embedding_policy,
            full_text_policy=full_text_policy,
        )
        self.db = db
        self.container = container

        texts = [f"{c.title}\n{c.content}" for c in chunks]
        embeddings = self.embedder.embed_texts(texts)
        count = 0
        for chunk, vec in zip(chunks, embeddings, strict=True):
            doc = chunk.model_dump()
            doc["id"] = chunk.chunk_id
            doc["embedding"] = vec
            container.upsert_item(doc)
            count += 1
        return count

    def retrieve(
        self,
        query: str,
        *,
        mode: RetrievalMode = "hybrid_rrf",
        top_k: int = 5,
        category_filter: str | None = None,
    ) -> RetrieveResponse:
        t0 = time.perf_counter()
        where_clause = "WHERE c.category = @category" if category_filter else ""
        params: list[dict] = []
        if category_filter:
            params.append({"name": "@category", "value": category_filter})

        terms = tokenize(query)[:8] or [query.strip().lower()[:32]]

        if mode == "vector":
            q_vec = self.embedder.embed_query(query)
            params.append({"name": "@vec", "value": q_vec})
            sql = (
                f"SELECT TOP {top_k} c.id, c.title, c.category, c.source_doc, c.content, "
                f"VectorDistance(c.embedding, @vec) AS score "
                f"FROM c {where_clause} "
                f"ORDER BY VectorDistance(c.embedding, @vec)"
            )
        elif mode == "bm25":
            term_placeholders = []
            for idx, term in enumerate(terms):
                pname = f"@t{idx}"
                params.append({"name": pname, "value": term})
                term_placeholders.append(pname)
            term_args = ", ".join(term_placeholders)
            sql = (
                f"SELECT TOP {top_k} c.id, c.title, c.category, c.source_doc, c.content "
                f"FROM c {where_clause} "
                f"ORDER BY RANK FullTextScore(c.content, {term_args})"
            )
        else:
            q_vec = self.embedder.embed_query(query)
            params.append({"name": "@vec", "value": q_vec})
            term_placeholders = []
            for idx, term in enumerate(terms):
                pname = f"@t{idx}"
                params.append({"name": pname, "value": term})
                term_placeholders.append(pname)
            term_args = ", ".join(term_placeholders)
            sql = (
                f"SELECT TOP {top_k} c.id, c.title, c.category, c.source_doc, c.content "
                f"FROM c {where_clause} "
                f"ORDER BY RANK RRF(VectorDistance(c.embedding, @vec), FullTextScore(c.content, {term_args}))"
            )

        query_kwargs: dict = {
            "query": sql,
            "parameters": params,
            "enable_cross_partition_query": category_filter is None,
        }
        if category_filter:
            query_kwargs["partition_key"] = category_filter

        ru_total = 0.0
        rows: list[dict] = []
        pages = self.container.query_items(**query_kwargs).by_page()
        for page in pages:
            rows.extend(list(page))
            headers = self.container.client_connection.last_response_headers or {}
            try:
                ru_total += float(headers.get("x-ms-request-charge", 0.0))
            except (TypeError, ValueError):
                pass

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        hits = []
        for idx, r in enumerate(rows[:top_k], start=1):
            raw_score = r.get("score")
            # For RRF/FullTextScore Cosmos does not project score in SELECT; use reciprocal rank
            score = round(float(raw_score), 6) if raw_score is not None else round(1.0 / (60 + idx), 6)
            hits.append(
                RetrievedHit(
                    chunk_id=r["id"],
                    title=r["title"],
                    category=r["category"],
                    source_doc=r["source_doc"],
                    content=r["content"],
                    score=score,
                    rank=idx,
                )
            )
        return RetrieveResponse(
            query=query,
            backend=self.backend_name,
            mode=mode,
            latency_ms=elapsed_ms,
            ru_charge=round(ru_total, 2),
            hits=hits,
        )

    def health_check(self) -> tuple[bool, str]:
        try:
            res = list(
                self.container.query_items(
                    query="SELECT VALUE COUNT(1) FROM c",
                    enable_cross_partition_query=True,
                )
            )
            cnt = res[0] if res else 0
            return True, f"cosmos_diskann_ready(container={self.settings.azure_cosmos_container}, docs={cnt})"
        except Exception as exc:
            return False, f"cosmos_diskann_error:{exc}"


def build_retriever(settings: Settings, backend: str | None = None) -> BaseRetriever:
    chosen = backend or settings.rag_backend
    embedder = get_embedder(settings.embedder_kind, settings.fastembed_cache_dir)
    if chosen == "azure_search":
        return AzureSearchRetriever(settings, embedder)
    if chosen == "cosmos_diskann":
        return CosmosDiskANNRetriever(settings, embedder)
    return LocalDualRetriever(embedder)
