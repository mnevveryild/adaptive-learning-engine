# Architecture and decisions

This document explains how the backend is built and, more importantly, **why**. The guiding
rule: use the simplest tool that solves the problem. Code where there is one right answer,
an LLM where the work is open-ended, an agent only where the number of steps is unknown.

## Big picture

```mermaid
flowchart LR
    Client[Client / Swagger] --> Routes[FastAPI routes]
    Routes --> Cache[(SQLite: generated_content)]
    Routes --> Gen[DayContentGenerator]
    Routes --> Grade[Graders]
    Routes --> Notebook[(SQLite: mistakes)]
    Gen --> Vocab[Vocabulary generator]
    Gen --> Grammar[Grammar workflow - LangGraph]
    Gen --> Agent[Resource agent - LangGraph ReAct]
    Gen --> Writing[Writing service]
    Gen --> Speak[Speaking prompt builder - code only]
    Vocab --> LLM[OpenAI]
    Grammar --> LLM
    Writing --> LLM
    Grade --> LLM
    Agent --> LLM
    Agent --> Tavily[Tavily search]
    Grammar --> Book[Grammar book PDF - optional]
```

Layers (`backend/app/`):

| Folder | Responsibility |
|---|---|
| `api/routes/` | HTTP only: validate input, call a service, map errors to status codes |
| `services/` | The actual work: generators, graders, workflows, cache, mistake recorder |
| `schemas/` | Pydantic contracts for every feature (also the LLM's structured output formats) |
| `rag/` | Reading the grammar book PDF and picking the right book units |
| `tools/` | External tools with guardrails (Tavily wrapper + URL allow-list) |
| `db/` | SQLAlchemy models (`GeneratedContent`, `Mistake`) |
| `core/` | Paths, `.env` settings, YAML config loading, exceptions |

## Generate once, cache forever

`GET /units/{unit_id}/days/{day}` goes through `get_or_create_content`:

1. Look up `(unit_id, day, level)` in `generated_content`.
2. If it exists **and** its `content_version` matches, return it.
3. Otherwise take a per-key lock, check again, generate, save and return.

**Why:** LLM calls are slow and cost money, and a lesson that changes on every visit is
useless for studying. The lock plus a unique constraint stops two simultaneous requests from
generating the same lesson twice.

`content_version` is built from the prompt versions of that day
(`DayContentGenerator.version_for`). Edit a prompt, bump its `PROMPT_VERSION`, and the content
regenerates on the next request. If regeneration fails, the old content is still served.

## LLM or code?

| Task | Who | Why |
|---|---|---|
| Choose and explain vocabulary, write lessons and tasks | LLM | Open-ended language work |
| Clean the word list, build the quiz, grade matching / multiple choice / fill-in | Code | One right answer; code is free, instant and never wrong about it |
| Judge open grammar answers, evaluate writing, sentence feedback | LLM | Many valid answers |
| Word count, word limits, overall score, URL checks | Code | Counting is not the LLM's strength |
| Day 6 speaking prompt | Code | Fixed template and known inputs: an LLM would add cost and randomness |
| Mistake notebook | Code | "Was it wrong?" is already decided by the grader |

## Guardrails: the prompt asks, the code checks

Every LLM output is validated before it is used:

- Structured outputs (`responses.parse` with a Pydantic model) force the right shape.
- Sentence feedback: every issue must quote text that is really in the student's sentence.
- Vocabulary: cleaning removes duplicate words (including spelling variants such as
  hyphen vs. space), drops entries with foreign scripts, and trims or rejects the wrong
  word count.
- Grammar exercises: a separate verifier call rejects wrong exercises, which are repaired.
- Day 3/4 links: URLs must come from the search results **and** match `sources.yaml`.
- Any invalid output raises `LLMResponseError`, which the API turns into a `502`.

Prompts are in English with numbered rules. Student and web text is wrapped in tags
(`<text>`, `<source>`, `<result>`) and declared as data, not instructions, to reduce prompt
injection.

## Why a function, a workflow or an agent?

| Day | Choice | Reason |
|---|---|---|
| 1, 5 | Plain functions | The steps are fixed and short |
| 2 | **LangGraph workflow**: generate, verify, repair (max 2 rounds) | The steps are known, but there is a loop with a stop condition. A graph makes the loop explicit and bounded |
| 3, 4 | **LangGraph ReAct agent**: think, search, think (max 3 searches) | Only here is the number of steps unknown: how many searches are needed depends on what comes back. The code still bounds the loop and checks every URL |
| 6 | Plain function | A template |

An agent is the most expensive and least predictable option, so it is used only where it is
actually needed.

## Day 2 and the grammar book

The book PDF is read with `pypdf` (outline to unit pages). An LLM call matches the unit's
`grammar_topic` to book units (`rag/unit_matcher.py`); you can override it with
`grammar_units` in `units.yaml`. The lesson is then written from those pages, in the
student's own words. Exercises are never copied from the book (copyright), and the PDF is
gitignored.

This is a small retrieval-augmented generation (RAG) setup that needs no vector database:
the book already has an outline, so selecting pages by outline is simpler and more accurate
than embeddings.

## Grading

- Day 1: pure code (`quiz_grader`).
- Day 2: **hybrid**. Exact answers are graded by code; only answers that are not an exact
  match go to one LLM call that judges them and writes feedback.
- Day 5: the LLM scores four criteria (1-5) and lists issues; code computes the word count,
  the limit check and the overall score from the four scores.

## Mistake notebook

After each grading step, wrong answers are saved to the `mistakes` table
(`services/mistake_recorder.py`): wrong quiz and grammar answers, and `error` issues from
sentence checks and writing. Suggestions are not mistakes. The same mistake is saved only once.
It is the base for a future review feature.

## Errors

| Error | HTTP |
|---|---|
| `LLMResponseError`, `SearchError` | 502 |
| `ConfigError` (e.g. missing Tavily key for Day 3/4) | 500 |
| Unknown unit | 404 |
| Grading before its day was opened | 404 |

## Testing

- `tests/unit` and `tests/integration` use **fakes only**: no API key or network needed.
- API tests replace dependencies with `app.dependency_overrides`.
- Pure functions (cleaning, scoring, prompt building) have direct unit tests.
- `evals/` holds quality checks against the real API (costs credits, run by hand).

## Not built yet

Angular frontend, Docker, GitHub Actions CI, a review feature based on the mistake
notebook, and the backlog listed in `CLAUDE.md`.
