from typing import Protocol
from urllib.parse import urlparse

from tavily import TavilyClient

from app.core.exceptions import SearchError
from app.schemas.resources import SearchResult

# Results outside the allowed sections are dropped, so we ask for more (same credit cost).
MAX_RESULTS = 10
SNIPPET_LENGTH = 400


class SearchTool(Protocol):
    def search(self, query: str, sources: list[str]) -> list[SearchResult]: ...


def _split_source(source: str) -> tuple[str, str]:
    """'site.com/some/section/' -> ('site.com', '/some/section')"""
    parsed = urlparse(source if "://" in source else f"https://{source}")
    host = (parsed.hostname or "").removeprefix("www.")
    return host, parsed.path.rstrip("/")


def source_domains(sources: list[str]) -> list[str]:
    """Only the domain names, for the search service."""
    return sorted({_split_source(source)[0] for source in sources})


def is_allowed_url(url: str, sources: list[str]) -> bool:
    """True if the URL is inside one of the trusted sources.

    A source is a domain ("site.com") or a section ("site.com/elementary").
    The section page itself is a list of lessons, so only pages UNDER it count.
    """
    parsed = urlparse(url)
    host = (parsed.hostname or "").removeprefix("www.")
    path = parsed.path.rstrip("/")
    for source in sources:
        source_host, source_path = _split_source(source)
        if host != source_host and not host.endswith(f".{source_host}"):
            continue
        if not source_path or path.startswith(f"{source_path}/"):
            return True
    return False


class TavilySearchTool:
    def __init__(self, client: TavilyClient) -> None:
        self._client = client

    def search(self, query: str, sources: list[str]) -> list[SearchResult]:
        try:
            response = self._client.search(
                query=query,
                include_domains=source_domains(sources),
                max_results=MAX_RESULTS,
                search_depth="basic",  # 1 credit; "advanced" costs 2
            )
        except Exception as exc:  # the SDK raises several error types
            raise SearchError(f"Web search failed: {exc}") from exc

        # The search filters only by domain; we also check the section and never trust
        # an outside service blindly.
        return [
            SearchResult(
                url=item["url"],
                title=item.get("title") or "",
                snippet=(item.get("content") or "")[:SNIPPET_LENGTH],
            )
            for item in response.get("results", [])
            if is_allowed_url(item["url"], sources)
        ]
