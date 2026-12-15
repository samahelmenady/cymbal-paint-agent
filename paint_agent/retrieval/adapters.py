"""Offline and Vertex-backed adapters implementing the same retrieval contract."""
from concurrent.futures import TimeoutError as FutureTimeout
from threading import Event, Thread
from typing import Callable

from .contracts import RetrievalResult


class MockRetrievalAdapter:
    def __init__(self, records=(), *, failure: Exception | None = None):
        self._records = tuple(records)
        self._failure = failure

    def search(self, query: str = "", *, limit: int = 10) -> RetrievalResult:
        if not isinstance(query, str) or not query.strip():
            return RetrievalResult("error", message="A non-empty search query is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            return RetrievalResult("error", message="limit must be an integer from 1 to 100")
        if self._failure is not None:
            return RetrievalResult("error", message="Offline retrieval failed",
                                   errors=(type(self._failure).__name__,))
        return RetrievalResult.from_records(self._records[:limit])


class VertexSearchAdapter:
    """Bounded wrapper for a callable that invokes the configured Vertex search tool.

    The callable should return a list of product-record mappings normalized from
    the SDK's authorized response fixtures; SDK response fields vary by version.
    """

    def __init__(self, search_callable: Callable[[str, int], list], *, timeout_seconds=8.0,
                 retries=1, retryable=(TimeoutError, ConnectionError)):
        if not callable(search_callable):
            raise TypeError("search_callable must be callable")
        if timeout_seconds <= 0 or retries < 0 or retries > 3:
            raise ValueError("Invalid retrieval timeout or retry count")
        self._search = search_callable
        self.timeout_seconds = timeout_seconds
        self.retries = retries
        self.retryable = retryable

    def search(self, query: str = "", *, limit: int = 10) -> RetrievalResult:
        if not isinstance(query, str) or not query.strip():
            return RetrievalResult("error", message="A non-empty search query is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            return RetrievalResult("error", message="limit must be an integer from 1 to 100")
        for attempt in range(self.retries + 1):
            outcome = []
            done = Event()

            def invoke():
                try:
                    outcome.append((True, self._search(query.strip(), limit)))
                except BaseException as exc:
                    outcome.append((False, exc))
                finally:
                    done.set()

            Thread(target=invoke, daemon=True).start()
            try:
                if not done.wait(self.timeout_seconds):
                    raise FutureTimeout()
                succeeded, raw = outcome[0]
                if not succeeded:
                    raise raw
                if raw is None:
                    raise ValueError("Vertex search returned no response")
                if not isinstance(raw, (list, tuple)):
                    raise ValueError("Vertex search response must be a list of records")
                return RetrievalResult.from_records(raw[:limit])
            except FutureTimeout:
                if attempt == self.retries:
                    return RetrievalResult("error", message="Product search timed out")
            except self.retryable:
                if attempt == self.retries:
                    return RetrievalResult("error", message="Product search is temporarily unavailable")
            except Exception as exc:
                return RetrievalResult("error", message="Product search failed",
                                       errors=(type(exc).__name__,))

        return RetrievalResult("error", message="Product search failed")
