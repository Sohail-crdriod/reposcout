# RepoScout — Project Specification

> The first part documents the working implementation. The original design brief follows for context. Use [README.md](README.md) for setup and the full benchmark. Try the [public deployment](https://reposcout.streamlit.app/).

## Implementation and interview guide

### What problem does this solve?

A developer starting a project often knows the task and stack but has no idea which repositories to study. A popular project can mention a tool once in its documentation. A smaller project may implement the exact workflow. RepoScout puts these choices side by side and shows the signals behind each recommendation.

**Thirty-second pitch.** “I built a GitHub repository recommender for developers looking for implementation examples. It translates a task into several searches, merges and filters candidates, then spends a limited number of API calls reading documentation. It combines lexical relevance with maintenance and popularity signals. Users can inspect the score, compare projects and save a shortlist. I built a precision-at-five harness so I can test ranking changes against GitHub’s default results.”

### Architecture

The CLI, web app and evaluator share one Python pipeline. Only the web interface needs a running server.

```mermaid
flowchart TD
    U[Streamlit web UI] --> S[search]
    C[Typer CLI] --> S
    S --> P[pipeline.run]
    E[Evaluation harness] --> P
    E -->|Raw task baseline| H
    P --> Q[Normalize task and build queries]
    Q --> H[GitHub REST client]
    H <-->|TTL and ETag| D[(SQLite)]
    H <-->|Serial HTTPS on miss or expiry| G[GitHub API]
    H --> M[Public repository metadata]
    M --> F[Filter and deduplicate]
    F --> A[Combine metadata and reciprocal ranks, reserve six discovery slots]
    A -->|README requests via same client| R[Clean README excerpts]
    R --> B[BM25, term coverage and retrieval rank]
    A --> W[Popularity, freshness and quality]
    B --> T[Weighted score]
    W --> T
    T --> V[Greedy diversity reranking]
    V --> O[Ranked report]
    O --> X[Cards, comparison and exports]
    O --> E2[Precision at five]
```

| Boundary | Code | Responsibility |
|---|---|---|
| Browser | [view.js](app/view.js), [style.css](app/style.css) | Render public results, local sorting, filters, comparison, downloads and browser bookmarks |
| Web adapter | [streamlit_app.py](app/streamlit_app.py) | Validate input, load credentials server-side and enforce 12 submissions per session |
| Orchestration | [pipeline.py](src/reposcout/pipeline.py) | Coordinate the request and return a serializable report with counts and warnings |
| Retrieval | [query_builder.py](src/reposcout/query_builder.py), [github_client.py](src/reposcout/github_client.py), [cache.py](src/reposcout/cache.py) | Normalize aliases, search, throttle calls and cache responses |
| Ranking | [models.py](src/reposcout/models.py), [enrich.py](src/reposcout/enrich.py), [scoring.py](src/reposcout/scoring.py) | Validate metadata, extract text, score and reduce redundancy |
| Measurement | [run_eval.py](eval/run_eval.py) | Compare ranked names with a small reference list for each workload |

### Walk through one request

1. Enter **Kubernetes monitoring with Prometheus** or use the first example. The tokenizer recognizes Kubernetes and Prometheus as technologies. Monitoring remains a regular keyword. Typing “k8s” reaches the same canonical term.
2. The builder tries combined fields, topics, a shorter pair of terms and a language or README variant. Two more searches can use alternate vocabulary, topics or targeted metadata sorted by stars. For supported phrases, related wording can earn a relevance floor of 0.35 plus 0.25 times the retrieval signal. The interface explains the match and lists related results by stars. Explicit filters apply to every variant. The optional username field accepts a handle with or without @. Leaving it blank searches across public accounts. Each variant uses the first page of 50 hits. The client also supports following GitHub pagination links.
3. Filter disabled, private, archived, forked and mirrored projects. The default configuration omits curated awesome lists and templates, with an exception for templates on build, create or scaffolding requests. Deduplicate by case-insensitive owner/name and retain each position across search lists. In the saved example, 198 eligible candidates remained.
4. Combine metadata coverage, cross-query agreement, popularity, freshness and quality. Where there are more than 30 candidates, take 24 by this score and six by best search position from the remainder. Retrieve at most 30 READMEs, trimming raw input to 8,000 characters apiece. A missing README leaves the repository in the pool. The app verifies zero-size candidates against the commits endpoint. Confirmed empty repositories bypass the ranker and receive zero, while an inconclusive check produces a warning and no recommendation.
5. Score the enriched documents, then select results greedily. The bundled example replayed six queries and 30 README responses from the benchmark cache, so its network counter reads zero. A cold run of those requests would make 36 calls. Open the task name under the results heading to see the exact queries and counts.
6. Show five results initially. Changing to 10 or 20, sorting, inspecting a score, saving or comparing projects uses the report already in the browser. The CLI can return up to 30. Sorting by stars or date reorders the returned pool. Rank numbers always represent the original recommendation order.

### Explain the ranking on a whiteboard

**Why keep the search positions?** A project ranked highly by several queries may be useful even with a sparse description. Each list contributes one vote per eligible project. A rank of 1 gives one vote and rank 22 gives half a vote. Dividing the sum by one plus itself limits the effect of overlapping queries. Shortlisting also gives non-language technology matches twice the weight of ordinary terms. Reserving six slots protects projects surfaced strongly by a single search. This introduces some popularity bias because the last two variants may be sorted by stars.

```text
votes      = sum of 21 / (20 + position) across matching lists
agreement  = votes / (1 + votes)
pre-score  = 0.36 × weighted metadata coverage + 0.29 × agreement
           + 0.25 × popularity + 0.05 × freshness + 0.05 × quality
```

BM25 gives more influence to uncommon matching words. Repeating a keyword has diminishing returns, and document length affects how much a hit counts. The repository name occurs three times to emphasize it. The remaining document includes owner, description, topics and cleaned README text. A project with zero matched terms is removed for task queries. Username-only browsing skips lexical scoring and normalizes popularity, freshness and quality to sum to 100%.

```text
coverage   = matching technology terms / distinct technology terms
retrieval  = 11 / (10 + best search position)
relevance  = 0.45 × normalized BM25 + 0.30 × coverage + 0.25 × retrieval
popularity = min(1, log(1 + stars) / log(50001))
freshness  = 0.5 ^ (age in months / 12)
quality    = positive metadata checks / 5
score      = 0.55 × relevance + 0.20 × popularity
           + 0.15 × freshness + 0.10 × quality
priority   = score − 0.08 × highest Jaccard similarity to a selected result
```

When there are no recognized technologies, coverage uses all extracted terms. Min-max normalization uses the current shortlist. Equal positive BM25 scores get 1 and all-zero scores get 0. Quality awards equal credit for a recognized license, a README over 500 characters, topics, repository size over 50 KB and a description.

**Worked example.** Prometheus Operator had 10,005 stars in the snapshot. Its popularity was 0.851, relevance 1, freshness nearly 1 and quality 1. The weighted score was about 0.970, displayed as 97/100. That is a relative score within this search. It does not estimate a 97% chance of success.

For diversity, take the union of topics and matched terms for each repository. If two sets share three elements out of five distinct elements, their Jaccard similarity is 0.6. The second project loses 4.8 priority points. The UI shows this adjustment separately so a user can understand why a lower-scoring repository sometimes appears higher.

### Interview questions worth practicing

**Why show five?** Five keeps the first decision manageable and aligns with precision@5. Compare Prometheus Operator and kube-prometheus for the demo. Prometheus Operator is useful for studying controller behavior. kube-prometheus is a starting point for a monitoring stack. The distinction depends on the developer’s goal. A longer list helps when the initial results miss a requirement.

**Why BM25?** A small candidate set can be indexed during the request. Exact package names carry strong information, and the matching evidence is easy to inspect. A limitation is vocabulary mismatch. A future experiment could compare lexical and hybrid retrieval on held-out tasks.

**What is the performance bottleneck?** GitHub I/O dominates a cold request. For N unique candidates and M shortlisted projects, metadata sorting costs O(N log N). Index construction scales with the total indexed tokens. Greedy reranking compares O(M²) pairs with small feature sets. M is capped at 30. Doubling the number of displayed results costs no additional requests in the web app.

**Why SQLite?** It works locally without another service. A cache hit within the TTL avoids the request. After expiry the client sends the saved ETag if available. HTTP 304 reuses the body and updates the timestamp. Separate instances do not share the database or request lock. For a larger deployment, add shared rate accounting, coalesce duplicate searches and bound cache growth.

**What happens when GitHub fails?** The HTTP client supports bounded retries. Interactive calls fail fast on quota exhaustion and show the reset time. If some results exist, the pipeline can return a partial report. After a README limit response, the client continues checking the cache for later projects without making more README requests until reset. The warning shows how many projects were affected and the retry time in the browser’s local time zone. Without a README, metadata still contributes. Incomplete searches and enrichment failures are flagged. The evaluator rejects flagged reports. If a search fails entirely the UI keeps the prior results visible with an error.

**How would you defend the evaluation?** “I measured Precision@5 on ten tasks with 40 reference repositories. The original system scored 22%. Better candidate selection and retrieval signals raised that to 30%. After adding related phrases and an empty-repository check, I ran all ten tasks again using a fresh cache. The latest version scored 28%, compared with 30% for the previous code on the same day and 4% for GitHub best match on the raw descriptions.”

**Why did the latest version lose a hit?** Both December 31 runs retrieved 33 of 40 references and shortlisted 30. Only the Redis task lost a top-five hit. Both versions shortlisted all four references, but `rq/rq` moved from fifth to seventh and `rmax/scrapy-redis` took fifth. The new queries changed retrieval positions and the pool used to normalize BM25. The [saved rankings and audit](README.md#saved-evidence) show the combined effect. Separating query expansion from the relevance adjustment would require switching each change on independently.

**How did you control for changing GitHub data?** The December 31 run used the latest code first with a fresh cache, then the previous code with identical responses reused. Only the Redis and vector tasks needed additional requests. Both versions used 60 search variants, ten baseline queries and 300 indexed README slots. The latest run made 365 network calls and the control made 16 more because of cache reuse. The [comparison script](eval/compare.py) checks the labels, top-five hits, retrieval stages and common baseline offline.

**What are the limits?** Nine tasks tied and one regressed. The pilot was labeled after seeing results, and the development tasks have sparse labels. No confirmed empty repository reached these shortlists, so a separate automated test checks that empty projects score zero and tiny projects with commits remain eligible. To evaluate generalization, freeze unseen tasks and have reviewers judge pooled results without revealing each system’s ranking.

**Where can this mislead users?** Frequent pushes can be automation. A long README can describe unrelated integrations. A missing detected license requires manual verification. Popularity favors established projects. README coverage does not prove the code works. Inspect the repository and its tests before adopting it.

### Two-minute demo

- Start from the snapshot, explain why two results address different needs, and open **Why this score?**
- Select **Compare** on two cards. Compare license, language, push date and matched terms. Save one project.
- Open the generated queries, rerun the same task and explain the cache counter. A first run on a new machine has an empty cache.
- Export the shortlist. Finish with the [ten-workload results](eval/results.json) and explain how incomplete labels limit the conclusions.

### Implementation decisions and status

The original brief below records the initial scope. These details reflect the delivered code.

- The app uses a Streamlit component for the interactive frontend. It never asks visitors to enter a token. Configure public-read credentials on the server or run anonymously.
- Configuration lives in [the packaged TOML file](src/reposcout/data/config.toml). The GitHub API version is 2026-03-10. The builder conservatively limits the entire query to 256 characters even though GitHub excludes operators and qualifiers from its documented limit. See [GitHub search](https://docs.github.com/en/rest/search/search) and [REST versioning](https://docs.github.com/en/rest/about-the-rest-api/api-versions).
- The client uses process-wide serial requests with minimum start intervals of six seconds for anonymous searches and two seconds for authenticated searches. Search and README entries expire after 24 hours and seven days respectively. Expired entries remain on disk until refreshed or cleared.
- The [README](README.md) records what was actually tested. Use [GitHub Actions](https://github.com/Sohail-crdriod/reposcout/actions) to check remote CI. A general ranking improvement claim requires further evaluation.

---

## Original design brief


## 1. What it is

RepoScout takes a plain-text description of a piece of work (for example, "deploy a multi-tenant app on Kubernetes with Terraform and Prometheus monitoring") and returns the **top 5 GitHub repositories** worth reading to get that work done, each with a score breakdown and a short reason.

The retrieval engine uses Python. The web interface uses a Streamlit component with vanilla JavaScript and CSS. No LLM is required. Ranking is deterministic and explainable.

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
    full_name: str
    html_url: str
    description: str | None
    stars: int
    forks: int
    open_issues: int
    language: str | None
    topics: list[str]
    license: str | None
    archived: bool
    fork: bool
    created_at: datetime
    pushed_at: datetime
    size_kb: int
    readme_excerpt: str | None = None


class ScoreBreakdown(BaseModel):
    relevance: float
    popularity: float
    freshness: float
    quality: float
    final: float
    matched_terms: list[str]
    why: str


class Recommendation(BaseModel):
    repo: Repo
    score: ScoreBreakdown
    rank: int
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
