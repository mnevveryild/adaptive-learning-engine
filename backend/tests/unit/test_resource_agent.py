from types import SimpleNamespace

import pytest

from app.core.exceptions import LLMResponseError
from app.schemas.resources import AgentStep, ResourcePick, SearchResult
from app.services.resource_agent import MAX_SEARCHES, ResourceAgent, clean_picks
from app.tools.web_search import is_allowed_url, source_domains

DOMAINS = ["learnenglish.britishcouncil.org"]
GOOD_URL = "https://learnenglish.britishcouncil.org/free-resources/reading/b1/holiday"
OTHER_URL = "https://learnenglish.britishcouncil.org/free-resources/reading/b1/hotel"


def search(query: str) -> AgentStep:
    return AgentStep(thought="t", action="search", query=query, picks=[])


def finish(*urls: str) -> AgentStep:
    picks = [ResourcePick(url=url, reason="fits") for url in urls]
    return AgentStep(thought="t", action="finish", query="", picks=picks)


class FakeClient:
    """Returns the given agent steps in order, like a scripted LLM."""

    def __init__(self, steps: list[AgentStep]) -> None:
        self.steps = list(steps)
        self.inputs: list[str] = []
        self.responses = self

    def parse(self, model: str, instructions: str, input: str, text_format: type) -> object:
        self.inputs.append(input)
        return SimpleNamespace(output_parsed=self.steps.pop(0))


class FakeSearchTool:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def search(self, query: str, domains: list[str]) -> list[SearchResult]:
        self.queries.append(query)
        return [
            SearchResult(url=GOOD_URL, title="A holiday blog", snippet="B1 reading"),
            SearchResult(url=OTHER_URL, title="A hotel review", snippet="B1 reading"),
        ]


def make_agent(steps: list[AgentStep]) -> tuple[ResourceAgent, FakeClient, FakeSearchTool]:
    client = FakeClient(steps)
    tool = FakeSearchTool()
    return ResourceAgent(client, "test", tool), client, tool  # type: ignore[arg-type]


def test_agent_searches_then_returns_the_picked_pages() -> None:
    agent, _, tool = make_agent([search("travel B1 reading"), finish(GOOD_URL)])

    result = agent.find("reading", "Travel", "B1", DOMAINS)

    assert tool.queries == ["travel B1 reading"]
    assert [r.url for r in result.resources] == [GOOD_URL]
    assert result.resources[0].title == "A holiday blog"  # title comes from the search
    assert result.searches == ["travel B1 reading"]


def test_agent_sees_the_search_results_in_the_next_step() -> None:
    agent, client, _ = make_agent([search("travel"), finish(GOOD_URL)])

    agent.find("reading", "Travel", "B1", DOMAINS)

    assert GOOD_URL in client.inputs[1]


def test_agent_is_told_to_finish_when_the_budget_is_used() -> None:
    steps = [search(f"query {i}") for i in range(MAX_SEARCHES)] + [finish(GOOD_URL)]
    agent, client, tool = make_agent(steps)

    result = agent.find("reading", "Travel", "B1", DOMAINS)

    assert len(tool.queries) == MAX_SEARCHES
    assert "no searches left" in client.inputs[-1]
    assert [r.url for r in result.resources] == [GOOD_URL]


def test_agent_cannot_search_beyond_the_budget() -> None:
    # The model ignores the "finish now" note and asks for one more search.
    steps = [search(f"query {i}") for i in range(MAX_SEARCHES + 1)]
    agent, _, tool = make_agent(steps)

    with pytest.raises(LLMResponseError):
        agent.find("reading", "Travel", "B1", DOMAINS)

    assert len(tool.queries) == MAX_SEARCHES


def test_agent_without_valid_picks_raises() -> None:
    invented = "https://learnenglish.britishcouncil.org/invented-page"
    agent, _, _ = make_agent([search("travel"), finish(invented)])

    with pytest.raises(LLMResponseError):
        agent.find("reading", "Travel", "B1", DOMAINS)


def test_clean_picks_drops_unseen_foreign_and_duplicate_urls() -> None:
    seen = {
        GOOD_URL: SearchResult(url=GOOD_URL, title="T", snippet=""),
        "https://evil.com/page": SearchResult(url="https://evil.com/page", title="E", snippet=""),
    }
    picks = [
        ResourcePick(url=GOOD_URL, reason="r"),
        ResourcePick(url=GOOD_URL, reason="again"),
        ResourcePick(url="https://evil.com/page", reason="r"),
        ResourcePick(url=OTHER_URL, reason="never searched"),
    ]

    resources = clean_picks(picks, seen, DOMAINS)

    assert [r.url for r in resources] == [GOOD_URL]


@pytest.mark.parametrize(
    ("url", "allowed"),
    [
        ("https://learnenglish.britishcouncil.org/a", True),
        ("https://www.learnenglish.britishcouncil.org/a", True),
        ("https://fake-learnenglish.britishcouncil.org.evil.com/a", False),
        ("https://britishcouncil.org/a", False),
        ("not a url", False),
    ],
)
def test_is_allowed_url(url: str, allowed: bool) -> None:
    assert is_allowed_url(url, DOMAINS) is allowed


SECTION = ["https://www.esl-lab.com/intermediate/"]


@pytest.mark.parametrize(
    ("url", "allowed"),
    [
        ("https://www.esl-lab.com/intermediate/hotel-reservations/", True),
        ("https://esl-lab.com/intermediate/hotel-reservations", True),
        ("https://www.esl-lab.com/intermediate/", False),  # the list page itself
        ("https://www.esl-lab.com/difficult/job-interview/", False),  # other section
        ("https://www.esl-lab.com/intermediateX/page", False),
    ],
)
def test_is_allowed_url_with_a_section(url: str, allowed: bool) -> None:
    assert is_allowed_url(url, SECTION) is allowed


def test_search_service_gets_only_domain_names() -> None:
    sources = [
        "https://linguapress.com/elementary/",
        "learnenglish.britishcouncil.org/free-resources/general/story-zone/a2-b1",
        "linguapress.com",
    ]

    assert source_domains(sources) == ["learnenglish.britishcouncil.org", "linguapress.com"]
