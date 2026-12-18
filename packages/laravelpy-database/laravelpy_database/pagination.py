"""LaravelPy Pagination."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union
import math


class PaginationResult:
    """
    LaravelPy Pagination Result.

    Represents a paginated result set with metadata.
    """

    def __init__(
        self,
        items: List[Any],
        total: int,
        per_page: int,
        current_page: int,
        page_name: str = "page",
    ) -> None:
        self.items = items
        self.total = total
        self.per_page = per_page
        self.current_page = current_page
        self.page_name = page_name

    @property
    def last_page(self) -> int:
        """Get the last page number."""
        if self.per_page == 0:
            return 0
        return math.ceil(self.total / self.per_page)

    @property
    def from_(self) -> Optional[int]:
        """Get the first item number."""
        if self.total == 0:
            return None
        return (self.current_page - 1) * self.per_page + 1

    @property
    def to(self) -> Optional[int]:
        """Get the last item number."""
        if self.total == 0:
            return None
        return min(self.current_page * self.per_page, self.total)

    @property
    def has_more_pages(self) -> bool:
        """Check if there are more pages."""
        return self.current_page < self.last_page

    @property
    def has_pages(self) -> bool:
        """Check if there are multiple pages."""
        return self.last_page > 1

    @property
    def next_page_url(self) -> Optional[str]:
        """Get the next page URL."""
        if not self.has_more_pages:
            return None
        return self._build_url(self.current_page + 1)

    @property
    def previous_page_url(self) -> Optional[str]:
        """Get the previous page URL."""
        if self.current_page <= 1:
            return None
        return self._build_url(self.current_page - 1)

    def _build_url(self, page: int) -> str:
        """Build a page URL."""
        return f"?{self.page_name}={page}"

    def url(self, page: int) -> str:
        """Get the URL for a given page."""
        return self._build_url(page)

    def on_first_page(self) -> bool:
        """Check if on the first page."""
        return self.current_page <= 1

    def on_last_page(self) -> bool:
        """Check if on the last page."""
        return self.current_page >= self.last_page

    def per_page(self) -> int:
        """Get the per page count."""
        return self.per_page

    def current_page(self) -> int:
        """Get the current page."""
        return self.current_page

    def last_page(self) -> int:
        """Get the last page."""
        return self.last_page

    def total(self) -> int:
        """Get the total count."""
        return self.total

    def count(self) -> int:
        """Get the number of items for current page."""
        return len(self.items)

    def is_empty(self) -> bool:
        """Check if result is empty."""
        return len(self.items) == 0

    def is_not_empty(self) -> bool:
        """Check if result is not empty."""
        return len(self.items) > 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "data": [item.to_dict() if hasattr(item, "to_dict") else item for item in self.items],
            "current_page": self.current_page,
            "first_page_url": self.url(1),
            "from": self.from_,
            "last_page": self.last_page,
            "last_page_url": self.url(self.last_page),
            "next_page_url": self.next_page_url,
            "path": "/",
            "per_page": self.per_page,
            "prev_page_url": self.previous_page_url,
            "to": self.to,
            "total": self.total,
        }

    def to_json(self, **kwargs: Any) -> str:
        """Convert to JSON."""
        import json
        return json.dumps(self.to_dict(), **kwargs)

    def with_path(self, path: str) -> "PaginationResult":
        """Set the path for URL generation."""
        # Would modify URL generation
        return self

    def appends(self, params: Dict[str, Any]) -> "PaginationResult":
        """Append query string parameters to pagination links."""
        # Would modify URL generation
        return self


class SimplePaginationResult:
    """
    LaravelPy Simple Pagination Result.

    Only provides next/previous navigation (no page numbers).
    """

    def __init__(
        self,
        items: List[Any],
        per_page: int,
        current_page: int,
        page_name: str = "page",
        has_more: bool = False,
    ) -> None:
        self.items = items
        self.per_page = per_page
        self.current_page = current_page
        self.page_name = page_name
        self.has_more = has_more

    @property
    def has_more_pages(self) -> bool:
        """Check if there are more pages."""
        return self.has_more

    @property
    def next_page_url(self) -> Optional[str]:
        """Get the next page URL."""
        if not self.has_more:
            return None
        return f"?{self.page_name}={self.current_page + 1}"

    @property
    def previous_page_url(self) -> Optional[str]:
        """Get the previous page URL."""
        if self.current_page <= 1:
            return None
        return f"?{self.page_name}={self.current_page - 1}"

    def url(self, page: int) -> str:
        """Get the URL for a given page."""
        return f"?{self.page_name}={page}"

    def on_first_page(self) -> bool:
        """Check if on the first page."""
        return self.current_page <= 1

    def count(self) -> int:
        """Get the number of items for current page."""
        return len(self.items)

    def is_empty(self) -> bool:
        """Check if result is empty."""
        return len(self.items) == 0

    def is_not_empty(self) -> bool:
        """Check if result is not empty."""
        return len(self.items) > 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "data": [item.to_dict() if hasattr(item, "to_dict") else item for item in self.items],
            "current_page": self.current_page,
            "first_page_url": self.url(1),
            "next_page_url": self.next_page_url,
            "path": "/",
            "per_page": self.per_page,
            "prev_page_url": self.previous_page_url,
        }

    def to_json(self, **kwargs: Any) -> str:
        """Convert to JSON."""
        import json
        return json.dumps(self.to_dict(), **kwargs)


class CursorPaginationResult:
    """
    LaravelPy Cursor Pagination Result.

    Uses cursor-based pagination for large datasets.
    """

    def __init__(
        self,
        items: List[Any],
        per_page: int,
        next_cursor: Optional[str] = None,
        previous_cursor: Optional[str] = None,
    ) -> None:
        self.items = items
        self.per_page = per_page
        self.next_cursor = next_cursor
        self.previous_cursor = previous_cursor

    @property
    def has_more(self) -> bool:
        """Check if there are more pages."""
        return self.next_cursor is not None

    @property
    def next_page_url(self) -> Optional[str]:
        """Get the next page URL."""
        if not self.has_more:
            return None
        return f"?cursor={self.next_cursor}"

    @property
    def previous_page_url(self) -> Optional[str]:
        """Get the previous page URL."""
        if not self.previous_cursor:
            return None
        return f"?cursor={self.previous_cursor}"

    def count(self) -> int:
        """Get the number of items for current page."""
        return len(self.items)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "data": [item.to_dict() if hasattr(item, "to_dict") else item for item in self.items],
            "next_cursor": self.next_cursor,
            "next_page_url": self.next_page_url,
            "previous_cursor": self.previous_cursor,
            "previous_page_url": self.previous_page_url,
            "per_page": self.per_page,
        }

    def to_json(self, **kwargs: Any) -> str:
        """Convert to JSON."""
        import json
        return json.dumps(self.to_dict(), **kwargs)


class Paginator:
    """
    LaravelPy Paginator.

    Creates pagination results from queries.
    """

    def __init__(self, query: Any, per_page: int, page: int, page_name: str = "page") -> None:
        self.query = query
        self.per_page = per_page
        self.page = page
        self.page_name = page_name

    def paginate(self) -> PaginationResult:
        """Create a pagination result."""
        # Get total count
        total = self.query._get_count_for_pagination()

        # Get results for current page
        self.query.for_page(self.page, self.per_page)
        items = self.query.get()

        return PaginationResult(
            items=items,
            total=total,
            per_page=self.per_page,
            current_page=self.page,
            page_name=self.page_name,
        )

    def simple_paginate(self) -> SimplePaginationResult:
        """Create a simple pagination result."""
        # Get one extra to check if there's a next page
        self.query.for_page(self.page, self.per_page + 1)
        items = self.query.get()

        has_more = len(items) > self.per_page
        if has_more:
            items = items[:self.per_page]

        return SimplePaginationResult(
            items=items,
            per_page=self.per_page,
            current_page=self.page,
            page_name=self.page_name,
            has_more=has_more,
        )


class CursorPaginator:
    """
    LaravelPy Cursor Paginator.

    Creates cursor-based pagination results.
    """

    def __init__(
        self,
        query: Any,
        per_page: int,
        cursor: Optional[str] = None,
        order_by: str = "id",
        direction: str = "asc",
    ) -> None:
        self.query = query
        self.per_page = per_page
        self.cursor = cursor
        self.order_by = order_by
        self.direction = direction

    def paginate(self) -> CursorPaginationResult:
        """Create a cursor pagination result."""
        query = self.query.clone()

        # Apply cursor
        if self.cursor:
            cursor_data = self._decode_cursor(self.cursor)
            if self.direction == "asc":
                query.where(self.order_by, ">", cursor_data[self.order_by])
            else:
                query.where(self.order_by, "<", cursor_data[self.order_by])

        # Order and limit
        query.order_by(self.order_by, self.direction)
        query.limit(self.per_page + 1)  # Get one extra to check for next page

        items = query.get()
        has_more = len(items) > self.per_page

        if has_more:
            items = items[:self.per_page]

        # Generate cursors
        next_cursor = None
        previous_cursor = None

        if items:
            last_item = items[-1]
            first_item = items[0]

            if self.direction == "asc":
                next_cursor = self._encode_cursor({self.order_by: getattr(last_item, self.order_by)})
                if self.cursor:
                    previous_cursor = self.cursor
            else:
                previous_cursor = self._encode_cursor({self.order_by: getattr(first_item, self.order_by)})
                if self.cursor:
                    next_cursor = self.cursor

        return CursorPaginationResult(
            items=items,
            per_page=self.per_page,
            next_cursor=next_cursor,
            previous_cursor=previous_cursor,
        )

    def _encode_cursor(self, data: Dict[str, Any]) -> str:
        """Encode cursor data."""
        import base64
        import json
        return base64.b64encode(json.dumps(data).encode()).decode()

    def _decode_cursor(self, cursor: str) -> Dict[str, Any]:
        """Decode cursor data."""
        import base64
        import json
        return json.loads(base64.b64decode(cursor).decode())


# Convenience functions
def paginate(query: Any, per_page: int = 15, page: Optional[int] = None, page_name: str = "page") -> PaginationResult:
    """Create a pagination result from a query."""
    paginator = Paginator(query, per_page, page or 1, page_name)
    return paginator.paginate()


def simple_paginate(query: Any, per_page: int = 15, page: Optional[int] = None, page_name: str = "page") -> SimplePaginationResult:
    """Create a simple pagination result from a query."""
    paginator = Paginator(query, per_page, page or 1, page_name)
    return paginator.simple_paginate()


def cursor_paginate(
    query: Any,
    per_page: int = 15,
    cursor: Optional[str] = None,
    order_by: str = "id",
    direction: str = "asc",
) -> CursorPaginationResult:
    """Create a cursor pagination result from a query."""
    paginator = CursorPaginator(query, per_page, cursor, order_by, direction)
    return paginator.paginate()