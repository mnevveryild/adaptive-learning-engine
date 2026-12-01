# AI-Powered English Learning Assistant

An open-source, single-user app that turns a unit-based English curriculum into a
**6-day study plan per unit**. Content is generated once by an LLM, cached in SQLite, and
graded by a mix of plain code (anything with one right answer) and LLM calls (open-ended work).

> Status: backend is complete for Days 1-6 plus a mistake notebook. The Angular frontend,
> Docker and CI are planned. See [docs/architecture.md](docs/architecture.md) for how it works
> and why.

## The 6-day plan

| Day | Feature | How it works |
|---|---|---|
| 1 | Vocabulary + quiz | LLM picks words, then enriches them in batches; code cleans the output and builds the quiz; code grades it |
| 2 | Grammar | Lesson written from your own grammar book pages (optional); generate, verify, repair workflow; code grades closed answers, one LLM call judges open ones |
| 3 | Reading | A search agent finds pages on trusted sites (Tavily) |
| 4 | Listening | Same agent, listening sources |
| 5 | Writing | LLM writes the task once; LLM evaluates your text; code counts words and the overall score |
| 6 | Speaking | A ready-to-paste prompt for a ChatGPT voice session, built by code (no LLM) |

Extras: sentence feedback (`POST /api/v1/feedback/sentence`) and a **mistake notebook**
(`GET /api/v1/mistakes`) that stores what you got wrong in the graded activities.

## Requirements

- Python 3.12 and [uv](https://docs.astral.sh/uv/)
- An OpenAI API key (all days)
- A free [Tavily](https://app.tavily.com) API key (only Days 3 and 4)

## Setup

```bash
cd backend
uv sync
```

Create a `.env` file in the **project root** (copy `.env.example`) and fill in your keys:

```
OPENAI_API_KEY=...
OPENAI_MODEL=...
TAVILY_API_KEY=...        # optional, Days 3 and 4 only
```

`.env` is gitignored. Never commit it.

Create the database and start the server (from `backend/`):

```bash
uv run python -m alembic upgrade head
uv run python -m uvicorn app.main:app --reload
```

Open the interactive API docs at http://127.0.0.1:8000/docs.

> On Windows, Smart App Control can block `.exe` launchers, so every command uses `python -m`.

### Run with Docker (instead of the steps above)

Needs Docker with Compose. Put your keys in `.env` (see above), then from the project root:

```bash
docker compose up --build
```

Open http://localhost:8080 for the app and http://localhost:8000/docs for the API docs.
The backend applies the database migrations on every start. `config/` (read-only) and
`data/` (database, optional grammar book) are mounted from your computer, so your data
stays outside the containers. After editing a YAML file in `config/`, restart with
`docker compose restart backend`. Stop with `docker compose down`.

### Optional: grammar book (Day 2)

If you own a grammar book PDF, put it at `data/sources/grammer-in-use.pdf`. Day 2 will then
build lessons from the matching book pages. Without it, Day 2 still works from the LLM's own
knowledge. `data/` is gitignored: do not publish copyrighted books.

## Configuration

All files are in `config/`:

| File | What it controls |
|---|---|
| `learner.yaml` | `level` (A1-C2), `feedback_language` (`tr` or `en`), `words_per_unit` (5-50) |
| `units.yaml` | The curriculum: unit `id`, `title`, `grammar_topic`, and an optional `grammar_units` list that overrides the automatic book-page matching |
| `sources.yaml` | Trusted sites for Day 3 (`reading`) and Day 4 (`listening`). A source can be a whole site or one section of it |

Example unit:

```yaml
units:
  - id: travel-holidays
    title: Travel and Holidays
    grammar_topic: "Future forms: will vs. going to"
```

## Frontend

Angular app in `frontend/` with a screen for every day (vocabulary and quiz, grammar,
reading, listening, writing, speaking), a mistake notebook and a sentence checker.
Needs Node 20.19+ or 22.12+ or 24+. In two terminals:

```bash
cd backend && uv run python -m uvicorn app.main:app --reload
cd frontend && npm install && npm start      # http://localhost:4200
```

`ng serve` proxies `/api` and `/health` to the backend (`frontend/proxy.conf.json`), so no CORS setup is needed.
Run the tests with `npm test -- --watch=false`.

## Using it

Each day's content is one request away:

```
GET  /api/v1/units                                   list units
GET  /api/v1/units/{unit_id}/days/{1-6}              get (or generate) the day's content
POST /api/v1/units/{unit_id}/days/1/quiz/grade       grade the vocabulary quiz
POST /api/v1/units/{unit_id}/days/2/exercises/grade  grade the grammar exercises
POST /api/v1/units/{unit_id}/days/5/evaluate         evaluate your writing
POST /api/v1/feedback/sentence                       check one sentence
GET  /api/v1/mistakes?unit_id=&source=               your mistake notebook
```

Content is generated on the first request and then served from the database. Changing a
prompt (and bumping its `PROMPT_VERSION`) regenerates that day's content on the next request.
Grading endpoints return `404` until you have opened their day.

## Development

Run these from `backend/`:

```bash
uv run python -m pytest                 # fakes only: no API key or network needed
uv run python -m ruff check .
uv run python -m alembic check          # are models and migrations in sync?
uv run python -m evals.run_sentence_feedback_eval   # real API calls: costs credits
```

Add packages with `uv add <package>`.

GitHub Actions (`.github/workflows/ci.yml`) runs ruff, the backend and frontend tests,
`alembic check` and a Docker build on every push to `main` and every pull request. It needs no secrets.

## Known limitations

- Quiz answers are sent to the client (single-user app, no cheating to prevent).
- Generating 30 words takes about 10 seconds.
- The Day 3/4 agent judges level from the page title, URL and snippet only.
- Day 6 caches the prompt on first open: if you open it before Day 1, the word list is empty.
