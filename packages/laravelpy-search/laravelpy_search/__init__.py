"""laravelpy-search: Search and vector search engine adapters."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List
import logging

logger = logging.getLogger(__name__)


@dataclass
class Searchable:
    """Trait for making models searchable."""
    searchable_fields: List[str] = field(default_factory=list)
    search_weights: Dict[str, float] = field(default_factory=dict)

    def to_search_dict(self) -> Dict[str, Any]:
        result: Dict[str, Any] = {}
        for field_name in self.searchable_fields:
            if hasattr(self, field_name):
                value = getattr(self, field_name)
                if value is not None:
                    result[field_name] = value
        return result


@dataclass
class SearchResult:
    """A single search result with score and model."""
    model: Any
    score: float = 1.0
    highlighter: Dict[str, List[str]] = field(default_factory=dict)

    def get_highlighted(self, field: str) -> str:
        if field in self.highlighter and self.highlighter[field]:
            return self.highlighter[field][0]
        return ""


@dataclass
class SearchQuery:
    """A search query builder."""
    query: str = ""
    page: int = 1
    per_page: int = 15
    filters: Dict[str, Any] = field(default_factory=dict)
    sorts: List[str] = field(default_factory=list)
    include: List[str] = field(default_factory=list)
    exclude: List[str] = field(default_factory=list)

    def where(self, field: str, value: Any) -> "SearchQuery":
        self.filters[field] = value
        return self

    def order_by(self, field: str, desc: bool = False) -> "SearchQuery":
        prefix = "-" if desc else ""
        self.sorts.append(f"{prefix}{field}")
        return self

    def paginate(self, page: int = None, per_page: int = None) -> "SearchQuery":
        if page is not None:
            self.page = page
        if per_page is not None:
            self.per_page = per_page
        return self


class SearchEngine:
    """Abstract search engine interface."""
    name: str = "search"

    def search(self, query: SearchQuery) -> List[SearchResult]:
        raise NotImplementedError

    def paginate(self, query: SearchQuery, page: int = 1, per_page: int = 15) -> Dict[str, Any]:
        results = self.search(query)
        total = len(results)
        start = (page - 1) * per_page
        end = start + per_page
        page_results = results[start:end]
        return {
            "results": page_results,
            "total": total,
            "per_page": per_page,
            "current_page": page,
            "last_page": (total + per_page - 1) // per_page if per_page > 0 else 1,
            "from": start + 1 if total > 0 else 0,
            "to": min(end, total) if total > 0 else 0,
            "links": {
                "first": "?page=1",
                "last": None,
                "next": None,
                "prev": None,
            },
        }

    def __and__(self, other: "SearchEngine") -> "SearchEngine":
        return self

    def __or__(self, other: "SearchEngine") -> "SearchEngine":
        return self


@dataclass
class VectorSearchResult(SearchResult):
    """A search result with vector similarity score."""
    vector_score: float = 0.0


class VectorSearchEngine(SearchEngine):
    """Abstract vector search engine interface."""
    def vector_search(
        self,
        embedding: List[float],
        query: SearchQuery,
    ) -> List[VectorSearchResult]:
        raise NotImplementedError

    def similarity(
        self,
        embedding_a: List[float],
        embedding_b: List[float],
    ) -> float:
        raise NotImplementedError


@dataclass
class EmbeddingResult:
    """Result from embedding generation."""
    text: str
    embedding: List[float]
    model: str = ""
    tokens: int = 0


class EmbeddingEngine:
    """Abstract embedding engine interface."""
    def embed(self, text: str) -> EmbeddingResult:
        raise NotImplementedError

    def embed_batch(self, texts: List[str]) -> List[EmbeddingResult]:
        return [self.embed(t) for t in texts]


@dataclass
class pgVectorEngine(VectorSearchEngine):
    """PostgreSQL pgvector integration engine."""
    connection_string: str = "postgresql://localhost/laravelpy"
    table_name: str = "search_indexes"
    embedding_column: str = "embedding"
    content_column: str = "content"

    def vector_search(
        self,
        embedding: List[float],
        query: SearchQuery,
    ) -> List[VectorSearchResult]:
        try:
            import psycopg2
            import psycopg2.extras

            conn = psycopg2.connect(self.connection_string)
            cur = conn.cursor()

            embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"

            query_sql = f"""
                SELECT id, {self.content_column},
                       1 - (<->{self.embedding_column}, %s::vector) as similarity
                FROM {self.table_name}
                WHERE {self.embedding_column} IS NOT NULL
                ORDER BY similarity DESC
                LIMIT 50
            """

            cur.execute(query_sql, (embedding_str,))
            rows = cur.fetchall()
            cur.close()
            conn.close()

            results = []
            for row in rows:
                results.append(VectorSearchResult(
                    model=row[1] if len(row) > 1 else None,
                    score=row[2] if len(row) > 2 else 0.0,
                ))
            return results

        except ImportError:
            logger.warning("psycopg2 not installed, falling back to basic search")
            return []
        except Exception as e:
            logger.error(f"Vector search error: {e}")
            return []

    def similarity(self, embedding_a: List[float], embedding_b: List[float]) -> float:
        if not embedding_a or not embedding_b:
            return 0.0
        if len(embedding_a) != len(embedding_b):
            raise ValueError("Embeddings must have the same dimension")

        dot_product = sum(a * b for a, b in zip(embedding_a, embedding_b))
        magnitude_a = sum(a * a for a in embedding_a) ** 0.5
        magnitude_b = sum(b * b for b in embedding_b) ** 0.5

        if magnitude_a == 0 or magnitude_b == 0:
            return 0.0

        return dot_product / (magnitude_a * magnitude_b)


@dataclass
class SearchableModel:
    """Base model class with searchable trait support."""
    __searchable_fields__: List[str] = field(default_factory=list)
    __searchable_weights__: Dict[str, float] = field(default_factory=dict)

    def searchable(self) -> Dict[str, Any]:
        result = {}
        for field in self.__searchable_fields__:
            if hasattr(self, field):
                value = getattr(self, field)
                weight = self.__searchable_weights__.get(field, 1.0)
                if value is not None:
                    # Only apply weight if value is numeric; keep strings as-is
                    if isinstance(value, (int, float)):
                        result[field] = value * weight
                    else:
                        result[field] = value
        return result


__all__ = [
    "Searchable",
    "SearchResult",
    "SearchQuery",
    "SearchEngine",
    "VectorSearchEngine",
    "VectorSearchResult",
    "EmbeddingEngine",
    "EmbeddingResult",
    "pgVectorEngine",
    "SearchableModel",
]