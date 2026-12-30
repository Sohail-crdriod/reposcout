# RepoScout — Project Specification

> Hand this file to the coding agent (Antigravity) as the single source of truth. Build in the milestone order in section 13. Do not skip ahead.

## 1. What it is

RepoScout takes a plain-text description of a piece of work (for example, "deploy a multi-tenant app on Kubernetes with Terraform and Prometheus monitoring") and returns the **top 5 GitHub repositories** worth reading to get that work done, each with a score breakdown and a short reason.

Pure Python. No LLM is required. Ranking is deterministic and explainable.

**Name:** RepoScout (rename freely).

## 2. Verdict: is this a good project?

**Yes, with two conditions.**

Why it's worth building:
- It exercises skills hiring managers screen for: REST API integration, authentication, pagination, rate-limit handling, caching, ranking/IR, testing, Docker, CI/CD, and deployment.
- It solves a real problem you have, so you'll actually use it and can demo it.

Conditions:
1. **Don't build "GitHub search with a nicer UI."** Plenty of repo-search tools exist. The differentiators are: (a) workload-to-query translation, (b) ranking on README content plus repository health, not just stars, and (c) an **evaluation harness** (section 11) that shows RepoScout beats GitHub's default sort on your own test workloads.
2. **Use the official GitHub REST API, not HTML scraping.** It's documented, stable, and has defined rate limits. Don't call it a "scraper" on the resume.

The evaluation harness matters most: it gives you honest, measurable numbers (for example precision@5) to put on the resume later instead of made-up ones.

## 3. Verified GitHub API facts (checked against docs.github.com on 2026-11-24)

| Fact | Value |
|---|---|
| Primary rate limit, unauthenticated | 60 requests/hour |
| Primary rate limit, authenticated (PAT) | 5,000 requests/hour |
| Search endpoint limit, authenticated | 30 requests/minute (code search excluded) |
| Search endpoint limit, unauthenticated | 10 requests/minute |
| Search results cap | Up to 1,000 results per search; `per_page` max 100 |
| Query limits | Query text over 256 characters is rejected; more than 5 `AND`/`OR`/`NOT` operators is rejected |
| Search sort options | `stars`, `forks`, `help-wanted-issues`, `updated`; default is best match |
| Incomplete results | A timed-out query returns partial matches with `incomplete_results: true` |
| Token permissions for repo search | None needed for a fine-grained token |
| Secondary limits | Max 100 concurrent requests; max 900 points/minute for REST (most GETs cost 1 point) |
| Concurrency advice | GitHub recommends **serial** requests, not concurrent |
| Rate-limit headers | `x-ratelimit-limit`, `-remaining`, `-used`, `-reset` (UTC epoch seconds), `-resource`; also `retry-after` |
| When limited | 403 or 429. If `retry-after` is set, wait that long. Else if `x-ratelimit-remaining` is 0, wait until `x-ratelimit-reset`. Else wait at least 1 minute, then back off exponentially and stop after N retries |
| Conditional requests | Send `If-None-Match` with the saved `ETag`. A `304` does **not** count against the primary limit, but only if the request is authenticated. Use identical parameters each time or the ETag differs |
| Repo qualifiers | `in:name,description,topics,readme`, `language:`, `topic:`, `stars:`, `forks:`, `pushed:`, `created:`, `archived:`, `fork:`, `license:`, `size:`, `is:public`, `good-first-issues:>n`, `help-wanted-issues:>n` |
| README endpoint | `GET /repos/{owner}/{repo}/readme` (send `Accept: application/vnd.github.raw+json` to get raw text) — standard GitHub REST endpoint, not re-verified this session |

Sources:
- https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api
- https://docs.github.com/en/rest/search/search
- https://docs.github.com/en/search-github/searching-on-github/searching-for-repositories
- https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api

## 4. Scope

**In scope (v1):**
- CLI (`reposcout "your workload text" --top 5`)
- Streamlit web UI
- Markdown and JSON export of results
- SQLite response cache with ETag support
- Evaluation harness
- Docker image, GitHub Actions CI, deployment

**Out of scope (v1):**
- Code search, user accounts, an LLM, a vector database, background crawling.

## 5. Pipeline

```
workload text
   │
   ▼
[1] Query builder ──► 3–6 GitHub search queries (each ≤256 chars, ≤5 boolean operators)
   │
   ▼
[2] Search client ──► candidate pool (dedupe by full_name, ~50–150 repos)
   │
   ▼
[3] Hard filters ──► drop archived, forks, mirrors, templates (configurable), "awesome-*" lists (configurable)
   │
   ▼
[4] Cheap pre-score ──► keep best ~30 using metadata only
   │
   ▼
[5] README enrichment ──► fetch README for those ~30 (serial, cached, truncated)
   │
   ▼
[6] Full scoring ──► BM25 relevance + popularity + freshness + quality
   │
   ▼
[7] Diversity re-rank ──► avoid 5 near-duplicate repos
   │
   ▼
top 5 + explanation
```

### Step 1 — Query builder (`query_builder.py`)
No LLM. Deterministic and testable.
- Lowercase, strip punctuation, remove stopwords.
- Detect known technologies using a curated alias dictionary in `data/tech_terms.yaml` (for example `k8s` → `kubernetes`, `tf` → `terraform`, `postgres` → `postgresql`). Keep multi-word terms intact (for example "github actions").
- Extract: **tech terms** (high weight), **intent terms** (for example "monitoring", "autoscaling"), and an optional **language hint** (for example `python`).
- Generate query variants, each validated by `validate_query()` against the 256-char and 5-operator limits:
  1. **Strict:** all top terms, `in:name,description,readme`.
  2. **Topic-based:** `topic:kubernetes topic:terraform` (the top 2–3 tech terms).
  3. **Relaxed:** the top 2–3 terms only.
  4. **Language-scoped:** add `language:X` when a hint exists.
- Append default qualifiers from config: `archived:false`, `fork:false`, `stars:>=N`, `pushed:>YYYY-MM-DD`.
- Return a list of `SearchQuery(q, sort, order, per_page)`.
- Search budget: at most 6 search calls per request, far below the 30/minute cap.

### Step 2 — Search client (`github_client.py`)
- `httpx.Client` with `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version` header, and a descriptive `User-Agent`.
- **Serial requests only** (GitHub's recommendation). Client-side throttle for search: min 2s between search calls.
- After every response, read the `x-ratelimit-*` headers and store them on the client.
- On 403/429: apply the rules in section 3 (`retry-after`, then `x-ratelimit-reset`, then 60s plus exponential backoff, capped at N retries). Raise `RateLimitExceeded` with the reset time if retries are exhausted.
- Handle `incomplete_results: true` by logging it and continuing with what came back.
- Follow `Link` headers for pagination; never build page URLs by hand.
- Typed errors: `AuthError`, `RateLimitExceeded`, `GitHubAPIError`.

### Step 3 — Cache (`cache.py`)
- Stdlib `sqlite3`. Table: `(key TEXT PRIMARY KEY, etag TEXT, body BLOB, fetched_at INTEGER)`.
- Key = method + URL + sorted params (identical params are required for ETags to match).
- On a cache hit: send `If-None-Match`. On `304`, reuse the body and refresh `fetched_at`.
- TTLs (configurable): search results 24h, README 7 days. Within TTL, skip the network entirely.

### Step 4 — README enrichment (`enrich.py`)
- `GET /repos/{owner}/{repo}/readme` with the raw media type.
- Truncate to the first 8,000 characters.
- Strip badges, image links, and HTML tags before indexing.
- A 404 means "no README": the repo gets a quality penalty, not an error.

## 6. Scoring (`scoring.py`)

All component scores are normalised to 0–1. The final score is a weighted sum. Weights live in `config.toml`.

```
final = 0.55 * relevance + 0.20 * popularity + 0.15 * freshness + 0.10 * quality
```

| Component | How |
|---|---|
| **relevance** | BM25 (`bm25s` library) over a document built from: name (repeated 3×), description, topics, README excerpt. The query is the extracted terms. Min-max normalise across the candidate pool. Blend with a **term-coverage** ratio (share of tech terms present in the document): `0.7*bm25 + 0.3*coverage`. |
| **popularity** | `min(log10(stars+1) / log10(CAP+1), 1)` with `CAP = 50_000`. Log-scaled and capped so mega-repos don't dominate. This mirrors the capped, log-scaled approach used by the OpenSSF Criticality Score. |
| **freshness** | Exponential decay on months since `pushed_at`: `0.5 ** (months / 12)`. |
| **quality** | Average of binary signals: has license, README length > 500 chars, has topics, not tiny (`size` > threshold), description present. |

Notes:
- Use `rank_bm25` instead of `bm25s` only if `bm25s` causes install trouble. `bm25s` is a fast, low-dependency BM25 implementation (`pip install bm25s`, uses SciPy sparse matrices).
- **Explainability is a feature.** Every result carries a `ScoreBreakdown` (the four components, matched terms, a one-line "why") and the UI shows it.
- **Diversity re-rank:** greedy selection. After picking each repo, penalise remaining candidates by their topic/term overlap with already-picked repos (simple Jaccard, penalty weight in config). This avoids five forks of the same idea.
- Weights are starting points. Tune them using the evaluation harness, not by feel.

## 7. Data models (`models.py`, pydantic)

```python
class Repo(BaseModel):
    full_name: str; html_url: str; description: str | None
    stars: int; forks: int; open_issues: int
    language: str | None; topics: list[str]
    license: str | None; archived: bool; fork: bool
    created_at: datetime; pushed_at: datetime; size_kb: int
    readme_excerpt: str | None = None

class ScoreBreakdown(BaseModel):
    relevance: float; popularity: float; freshness: float; quality: float
    final: float; matched_terms: list[str]; why: str

class Recommendation(BaseModel):
    repo: Repo; score: ScoreBreakdown; rank: int
```

## 8. Repository layout

```
reposcout/
├── src/reposcout/
│   ├── __init__.py
│   ├── config.py            # load config.toml + env vars
│   ├── models.py
│   ├── query_builder.py
│   ├── github_client.py
│   ├── cache.py
│   ├── enrich.py
│   ├── scoring.py
│   ├── pipeline.py          # orchestrates steps 1–7
│   ├── export.py            # markdown / json
│   ├── cli.py               # typer entrypoint
│   └── data/tech_terms.yaml
├── app/streamlit_app.py     # UI
├── eval/
│   ├── workloads.yaml       # 10–15 test workloads with hand-picked relevant repos
│   └── run_eval.py          # precision@5 vs GitHub default sort
├── tests/
│   ├── test_query_builder.py
│   ├── test_scoring.py
│   ├── test_client.py       # mocked HTTP: rate limits, 304s, pagination
│   └── test_pipeline.py
├── .github/workflows/ci.yml
├── .streamlit/secrets.toml.example
├── Dockerfile
├── pyproject.toml
├── config.toml
├── requirements.txt         # needed for Streamlit Community Cloud
├── .env.example
├── .gitignore
├── LICENSE                  # MIT
└── README.md
```

## 9. Tech stack

| Purpose | Choice |
|---|---|
| Language | Python 3.12 (Streamlit Community Cloud defaults to 3.12) |
| HTTP | `httpx` |
| Models/config | `pydantic`, stdlib `tomllib`, `pyyaml` |
| Ranking | `bm25s` |
| CLI | `typer` |
| UI | `streamlit` |
| Cache | stdlib `sqlite3` |
| Tests | `pytest`, `pytest-cov`, `respx` (to mock httpx) |
| Lint/format | `ruff` |
| Types | `mypy` (optional) |

## 10. Security and abuse

- **Never commit tokens.** Put `GITHUB_TOKEN` in `.env` (gitignored) locally. Commit only `.env.example` and `.streamlit/secrets.toml.example`.
- Use a **fine-grained PAT with no extra permissions**. Repo search needs none.
- A hosted app that uses your token lets strangers spend your 5,000/hour. Mitigations: (a) lean on the cache, (b) a per-session request cap in the UI, (c) a "paste your own token" field that is never stored or logged.
- Never log the token. Redact `Authorization` in any debug output.

## 11. Evaluation harness (the part that makes this project credible)

1. Write 10–15 realistic workloads in `eval/workloads.yaml`. For each, hand-label 3–5 repos you judge genuinely useful (`relevant: [owner/name, ...]`).
2. `run_eval.py` runs two systems for each workload:
   - **Baseline:** GitHub search with the raw text, default sort (best match), top 5.
   - **RepoScout:** the full pipeline, top 5.
3. Report **precision@5** per workload and the average, as a table in the README.
4. Use the results to tune the weights in section 6.

Only put numbers on your resume that this harness actually produced. Label the set size honestly (for example "on a 12-workload hand-labelled set").

## 12. Testing, CI, containerisation, hosting

**Tests:** every module has unit tests. The client tests must cover: normal response, pagination via `Link`, 304 reuse, 403 with `retry-after`, 403 with `x-ratelimit-remaining: 0`, 429 backoff, and retry exhaustion. Never hit the real API in CI.

**CI (`.github/workflows/ci.yml`):** on push and pull request: checkout, set up Python 3.12, install, `ruff check`, `ruff format --check`, `pytest --cov`. Add a status badge to the README.

**Docker:** slim Python base image, non-root user, install from `requirements.txt`, `CMD ["streamlit", "run", "app/streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]`. Pass the token via environment variable at runtime, never bake it into the image.

**Hosting (recommended): Streamlit Community Cloud.** Verified steps from the Streamlit docs:
1. Push the repo to GitHub.
2. Go to share.streamlit.io → **Create app** → "Yup, I have an app".
3. Enter repository, branch, and the entry file (`app/streamlit_app.py`).
4. Open **Advanced settings**: pick Python 3.12 and paste your `secrets.toml` contents into the **Secrets** field (`GITHUB_TOKEN = "..."`). Save.
5. Deploy. Read the secret in code via `st.secrets["GITHUB_TOKEN"]`, falling back to the `GITHUB_TOKEN` environment variable for CLI and Docker use.
6. Keep `requirements.txt` current: Community Cloud installs dependencies from a dependency file in your repo (this spec did not re-read the exact rules; check Streamlit's "App dependencies" page). Keep the `Dockerfile` in sync for container hosting.

Alternative: run the Docker image on any container host you prefer. Hosting options other than Streamlit were not researched for this spec.

Streamlit Community Cloud sources:
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management

## 13. Milestones (build in this order, commit after each)

1. **Skeleton:** project layout, `pyproject.toml`, ruff, pytest, CI running green on an empty test.
2. **GitHub client:** auth, pagination, rate-limit handling, typed errors, full mocked tests.
3. **Cache + ETag:** SQLite cache, conditional requests, TTLs, tests.
4. **Query builder:** tech-term dictionary, variants, query validation, tests.
5. **Scoring:** BM25 + popularity + freshness + quality + diversity, tests with fixed fixtures.
6. **Pipeline + CLI:** end to end, Markdown/JSON export.
7. **Streamlit UI:** input box, filters (language, min stars, recency), result cards with score breakdown.
8. **Evaluation harness:** workloads, baseline vs RepoScout, results table in README.
9. **Docker + deploy:** Dockerfile, Streamlit Community Cloud, live URL in README.
10. **Polish:** README with architecture diagram, demo GIF, badges, license.

## 14. Pushing to GitHub

```bash
git init
git add .
git status            # confirm .env and secrets.toml are NOT listed
git commit -m "Initial commit: project skeleton"
git branch -M main
git remote add origin https://github.com/<you>/reposcout.git
git push -u origin main
```
- Create the repo on GitHub first, empty (no README), then run the above.
- Add repo topics (for example `python`, `github-api`, `bm25`, `streamlit`, `recommendation`), a one-line description, and the live URL.
- Pin the repo on your GitHub profile.
- Commit in small steps following section 13; a readable history is part of the portfolio value.

## 15. README outline

Title and one-line pitch · live demo link · CI badge · demo GIF · the problem · how it works (pipeline diagram) · ranking formula · evaluation results table · quick start (CLI, Streamlit, Docker) · configuration · rate-limit and caching notes · security notes · limitations · license.

## 16. Known limitations to state honestly in the README

- GitHub search returns at most 1,000 results per query, and repository content beyond the README can't be searched through repository search.
- Ranking quality depends on README quality; repos with thin READMEs are disadvantaged.
- The tech-term dictionary is hand-curated and won't know every tool.
- No semantic matching (synonyms the dictionary misses will be missed). A later version could add embeddings.

## 17. Instructions for the coding agent

- Read this whole file before writing any code.
- Implement **one milestone at a time** from section 13. Stop after each and show what was built and how it was tested.
- Do not add dependencies beyond section 9 without asking.
- Follow the API facts in section 3 exactly. If something contradicts the live API behaviour, say so rather than silently changing it.
- Never hard-code or print a token. Never make real network calls in tests.
- Keep functions small, typed, and covered by tests. Run `ruff` and `pytest` before declaring a milestone done.

Suggested first prompt:
> Read PROJECT_SPEC.md completely. Implement Milestone 1 only. When done, show me the file tree, the CI workflow, and the output of `ruff check` and `pytest`. Wait for my approval before Milestone 2.

## 18. Notes on Antigravity

A Google codelab on Antigravity shows it recognising a `.agents/` directory (with `agents.md`, `skills/`, `workflows/`) and keeping specs in a `production_artifacts/` folder. It does not show how to load a finished spec you wrote yourself. The simplest approach: open an empty folder in Antigravity, drop this file in the root, and use the first prompt in section 17. Check Antigravity's own docs if its behaviour has changed.
