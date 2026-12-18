"""Tests for laravelpy-search package."""

from laravelpy_search import (
    Searchable,
    SearchResult,
    SearchQuery,
    SearchEngine,
    VectorSearchEngine,
    VectorSearchResult,
    EmbeddingEngine,
    EmbeddingResult,
    pgVectorEngine,
    SearchableModel,
)


def test_searchable_dataclass():
    """Test Searchable trait dataclass."""
    s = Searchable(searchable_fields=["title", "content"], search_weights={"title": 2.0})
    assert s.searchable_fields == ["title", "content"]
    assert s.search_weights == {"title": 2.0}


def test_search_result():
    """Test SearchResult dataclass."""
    result = SearchResult(model="test_model", score=0.85)
    assert result.model == "test_model"
    assert result.score == 0.85
    assert result.get_highlighted("title") == ""


def test_search_query():
    """Test SearchQuery builder."""
    q = SearchQuery()
    q.query = "lorem ipsum"
    q.where("status", "published")
    q.order_by("created_at", desc=True)
    q.paginate(page=2, per_page=10)

    assert q.query == "lorem ipsum"
    assert q.filters == {"status": "published"}
    assert q.sorts == ["-created_at"]
    assert q.page == 2
    assert q.per_page == 10


def test_search_engine_abstract():
    """Test SearchEngine is abstract."""
    engine = SearchEngine()
    # Should have name attribute
    assert engine.name == "search"


def test_vector_search_result():
    """Test VectorSearchResult extends SearchResult."""
    result = VectorSearchResult(model="test", score=0.95, vector_score=0.92)
    assert result.model == "test"
    assert result.score == 0.95
    assert result.vector_score == 0.92


def test_pgvector_engine():
    """Test pgVectorEngine exists and has correct attributes."""
    engine = pgVectorEngine(
        connection_string="postgresql://localhost/laravelpy",
        table_name="search_indexes",
    )
    assert engine.connection_string == "postgresql://localhost/laravelpy"
    assert engine.table_name == "search_indexes"
    assert engine.embedding_column == "embedding"
    assert engine.content_column == "content"


def test_searchable_model():
    """Test SearchableModel base class with searchable fields."""
    class TestModel(SearchableModel):
        __searchable_fields__ = ["name", "description"]
        __searchable_weights__ = {"name": 1.0, "description": 0.5}

        def __init__(self):
            self.name = "Test"
            self.description = "A test model"

    model = TestModel()
    searchable = model.searchable()
    assert "name" in searchable
    assert "description" in searchable


def test_cosine_similarity():
    """Test cosine similarity calculation."""
    engine = pgVectorEngine()

    # Test with identical vectors
    a = [1.0, 0.0, 0.0]
    b = [1.0, 0.0, 0.0]
    assert abs(engine.similarity(a, b) - 1.0) < 0.001

    # Test with orthogonal vectors
    a = [1.0, 0.0, 0.0]
    b = [0.0, 1.0, 0.0]
    assert abs(engine.similarity(a, b) - 0.0) < 0.001

    # Test with opposite vectors
    a = [1.0, 0.0, 0.0]
    b = [-1.0, 0.0, 0.0]
    assert abs(engine.similarity(a, b) - (-1.0)) < 0.001


def test_embedding_result():
    """Test EmbeddingResult dataclass."""
    result = EmbeddingResult(
        text="Hello world",
        embedding=[0.1, 0.2, 0.3],
        model="text-embedding-3-small",
        tokens=10,
    )
    assert result.text == "Hello world"
    assert result.embedding == [0.1, 0.2, 0.3]
    assert result.model == "text-embedding-3-small"
    assert result.tokens == 10


def test_search_query_pagination():
    """Test SearchQuery pagination."""
    q = SearchQuery()
    q.paginate(page=1, per_page=5)
    assert q.page == 1
    assert q.per_page == 5

    q2 = SearchQuery().paginate(page=3, per_page=10)
    assert q2.page == 3
    assert q2.per_page == 10


if __name__ == "__main__":
    test_searchable_dataclass()
    test_search_result()
    test_search_query()
    test_search_engine_abstract()
    test_vector_search_result()
    test_pgvector_engine()
    test_searchable_model()
    test_cosine_similarity()
    test_embedding_result()
    test_search_query_pagination()
    print("All tests passed!")