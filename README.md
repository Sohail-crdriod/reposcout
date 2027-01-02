# RepoScout

[![CI](https://github.com/Sohail-crdriod/reposcout/actions/workflows/ci.yml/badge.svg)](https://github.com/Sohail-crdriod/reposcout/actions/workflows/ci.yml)

Describe a development task, discover public GitHub projects to study and inspect why each one ranks. Start with five recommendations, expand to 10 or 20, compare three projects side by side and export a shortlist. The web app includes a real search snapshot for offline demos.

[Open the live app](https://reposcout-sohail.vercel.app/) · [Architecture and interview guide](PROJECT_SPEC.md#implementation-and-interview-guide) · [Benchmark results](eval/results.json) · [CI workflow](.github/workflows/ci.yml) · [MIT license](LICENSE)

![RepoScout discovery, score breakdown and comparison views](docs/demo.gif)

## Run locally

From the repository root with Python 3.12 installed, run the following commands.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
streamlit run app/streamlit_app.py
```

Open [localhost on port 8501](http://localhost:8501). Choose the Kubernetes example and click **Scout repos** to perform the search. A fresh installation starts with an empty cache. The initial example is a bundled snapshot, and the task dropdown shows the date and query details.

For the CLI, use a second terminal with the same environment activated.

```bash
reposcout "Kubernetes monitoring with Prometheus"
reposcout "Redis task queue" --language Python --stars 100 --days 365 --top 10 --output picks.json
reposcout "Go HTTP router with middleware" --output picks.md
```

Use the sun or moon button to change themes. The app initially follows the device setting and remembers manual changes in the browser. In **Compare**, choose **Differences only** to hide rows whose displayed values are identical. On narrow screens, swipe horizontally across the table. The metric labels stay in place.

Under **Filters → GitHub user**, enter a username with or without `@`, or enter a full name with spaces and submit to see up to 30 matching profiles. Choose a handle to run the repository search. A full-name lookup uses one additional GitHub search and session request. Leave the task empty to browse that account’s eligible public projects by popularity, freshness and quality, or add keywords for task-specific ranking. User searches include zero-star projects by default. The last-push window and other filters still apply.

### Credentials and data

- Anonymous public searches work without setup. For repeated searches, set `GITHUB_TOKEN` in the environment or a local `.env` file using [.env.example](.env.example). Use a fine-grained token restricted to public read access. Streamlit also accepts [.streamlit/secrets.toml](.streamlit/secrets.toml.example). Never commit credentials.
- Search phrases are sent to GitHub. The local SQLite file contains query URLs and public responses, including README text. Avoid confidential inputs. Shut down the app before deleting `reposcout.sqlite` to clear the cache. Saved projects and their search terms stay in browser local storage until removed or browser data is cleared.
- Each uncached task uses up to six searches and 30 README requests. A shortlisted repository reported as 0 KB needs one extra commit check. Anonymous access is limited to 60 core requests per hour and 10 searches per minute. A cold query can take a minute. The web app caps submissions at 12 per session. A new session resets that cap. Add centralized quotas before exposing a shared token to unrestricted traffic. See [GitHub rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) and [repository search](https://docs.github.com/en/rest/search/search).
- The server caches searches for 24 hours and README responses for seven days. An expired response with an ETag is revalidated. Results can lag upstream changes. The app warns about partial results and does not silently substitute example data for live results.

## How it works

```mermaid
flowchart LR
  A[Task] --> B[Query variants]
  B --> C[GitHub REST client]
  C <--> D[(SQLite cache)]
  C --> E[Filter and deduplicate]
  E --> F[Shortlist 30]
  F --> G[README enrichment]
  G --> H[BM25 and project signals]
  H --> I[Diversity reranking]
  I --> J[Web UI or CLI]
```

The query builder expands [technology aliases](src/reposcout/data/tech_terms.yaml) and [intent phrases](src/reposcout/data/intent_terms.yaml). For example, “Go HTTP router with middleware” also looks for web frameworks written in Go. Four best-match searches are supplemented by up to two star-sorted searches. Every explicit filter stays attached. Selecting a username is optional.

After filtering, each query contributes one rank per repository. The shortlist normally has 24 places for metadata and cross-query agreement, plus six places for otherwise overlooked high-ranking hits. Build and scaffolding requests can include templates. The README budget stays at 30.

For searches such as “background jobs”, RepoScout uses [related phrases](src/reposcout/data/related_phrases.yaml) like “task runner” in the last two query slots. A related phrase in a project can earn partial relevance even when none of the original words appear. **Why this score?** names the phrase. This is a curated vocabulary, so unfamiliar paraphrases can still be missed.

**Related projects** shows up to three other results with shared topics or matched terms, ordered by GitHub stars. It uses the current result set without fetching social activity or making extra requests.

GitHub can return a push date for an empty repository. For 0 KB projects, RepoScout checks for commits before ranking. Confirmed empty projects receive 0/100 and appear last in Best match. They do not affect other projects’ BM25 scores or diversity. A missing README alone does not disqualify a project. Failed commit checks are reported and the unverified project is skipped.

The score combines 55% relevance, 20% log-scaled popularity, 15% freshness and 10% documentation and metadata quality. Relevance combines normalized BM25 (45%), term coverage (30%) and the best position across query variants (25%). The selection step discounts overlapping topics. Open **Why this score?** to see matching evidence and the diversity adjustment. Change [weights and cache settings](src/reposcout/data/config.toml) or [technology aliases](src/reposcout/data/tech_terms.yaml) and restart the process.

The system uses lexical matching. It can miss unfamiliar synonyms, rank incidental mentions highly or discard a relevant project during metadata filtering. Searches cover a bounded candidate pool and do not inspect implementation files. Scores depend on the current pool. Inspect the code, maintenance history and license before adopting a dependency.

## Evaluation

The [workloads](eval/workloads.yaml) contain ten developer tasks. The harness compares GitHub best match for each verbatim task with the end-to-end system. Precision@5 is the number of distinct matching repository names in the first five results divided by five.

### Full benchmark · December 31, 2026 UTC

**RepoScout matched 14 of 50 top-five slots (28%), down from 15 of 50 (30%) in the previous run.** Nine tasks tied and one declined. GitHub best match returned two labeled hits (4%). The original RepoScout run scored 22%.

The first two columns show the December 30 runs. **Control** reruns the previous ranking code on December 31. **Latest** uses the new related phrases and empty-repository check. Both December 31 runs use the same GitHub baseline lists.

| Task | Initial | Previous | Control | Latest | GitHub (latest) |
|---|---:|---:|---:|---:|---:|
| Kubernetes monitoring with Prometheus | 60% | 40% | 40% | 40% | 0% |
| Build a FastAPI backend with PostgreSQL | 0% | 20% | 20% | 20% | 0% |
| React analytics dashboard with charts | 20% | 20% | 20% | 20% | 0% |
| Provision an AWS EKS cluster using Terraform | 20% | 40% | 40% | 40% | 0% |
| Python distributed task queue with Redis | 20% | 40% | 40% | 20% | 0% |
| Go HTTP router with middleware | 40% | 60% | 60% | 60% | 20% |
| Kubernetes GitOps continuous delivery | 40% | 40% | 40% | 40% | 20% |
| Vector similarity search in Python | 0% | 20% | 20% | 20% | 0% |
| Rust async web server | 20% | 20% | 20% | 20% | 0% |
| Collect container logs and forward to Elasticsearch | 0% | 0% | 0% | 0% | 0% |
| **Mean** | **22%** | **30%** | **30%** | **28%** | **4%** |

| Across ten tasks | Initial | Previous | Control | Latest |
|---|---:|---:|---:|---:|
| Eligible candidates, counted per task | 1,488 | 1,920 | 1,915 | 1,933 |
| Labeled projects in candidate pools | 24/40 | 33/40 | 33/40 | 33/40 |
| Labeled projects shortlisted | 18/40 | 30/40 | 30/40 | 30/40 |
| Labeled projects in top five | 11/50 | 15/50 | 15/50 | 14/50 |
| Repository searches excluding baseline | 44 | 60 | 60 | 60 |
| README slots | 300 | 300 | 300 | 300 |

**Where the result changed.** For Python distributed task queues with Redis, all four reference projects reached the shortlist in both December 31 runs. The last two searches changed from task queue and its GitHub topic to “background jobs” and “job queue”. The first four recommendations held their positions. At fifth, `rmax/scrapy-redis` replaced `rq/rq`. A replay of the cached results placed `rq/rq` seventh. The loss occurred after shortlisting. Vector similarity search also used new phrases, but only the order of its top five changed.

**How to interpret this.** The latest search found 18 more eligible candidates than the control without increasing labeled coverage. All 300 shortlisted entries in each December 31 run had indexed README text, so this benchmark did not exercise the empty-repository rule. A [separate regression test](tests/test_pipeline.py) covers empty and tiny repositories. The ten tasks guided development, the first task was labeled after the pilot, and each task has only three to five reference projects. A useful unlisted repository counts as a miss. These numbers describe this development set only.

### Saved evidence

| Run | Ranking code | Rankings | Retrieval audit |
|---|---|---|---|
| Initial | `65137e9` | [Top five](eval/before/results.json) | [Stages](eval/before/retrieval-audit.json) |
| Previous | `59c02c4` | [Top five](eval/previous/results.json) | [Queries and stages](eval/previous/retrieval-audit.json) |
| Control | `2ed7c07` | [Top five](eval/control/results.json) | [Queries and stages](eval/control/retrieval-audit.json) |
| Latest | `bb45a8f` | [Top five](eval/results.json) | [Queries and stages](eval/retrieval-audit.json) |

The latest run started with an empty SQLite cache and made **365 GitHub API calls**, including ten baseline searches. The control reused identical requests from that cache and made 16 additional calls for missing searches and documents. These network totals reflect different cache conditions. Both requested 60 RepoScout searches and 300 README slots. The evaluator rejects warnings and incomplete results.

### Reproduce the comparison

Run from the repository root after installing the package. The first command is offline. The other commands query GitHub and write to a separate output directory to preserve the published comparison.

```bash
python eval/compare.py
python eval/run_eval.py --limit 1 --output-dir /tmp/reposcout-sample
python eval/run_eval.py --output-dir /tmp/reposcout-run
```

For a fresh comparison with the previous code, use the same interpreter, tasks, output script and working directory for both runs. Start with a clean cache in a temporary directory. Set `GITHUB_TOKEN` in the environment for public read access.

```bash
root="$PWD"
work=$(mktemp -d)
git archive 2ed7c07 src | tar -x -C "$work"
(
  cd "$work"
  PYTHONPATH="$root/src" python "$root/eval/run_eval.py" --output-dir latest
  PYTHONPATH="$work/src" python "$root/eval/run_eval.py" --output-dir control
)
```

GitHub activity, search ordering and the rolling last-push cutoff can change future results. Without `--output-dir`, a full run overwrites the latest rankings and audit in `eval/`. Keep the archived runs intact.

## Tests and deployment

```bash
ruff check
ruff format --check
pytest --cov=reposcout --cov-report=term-missing
docker build -t reposcout:local .
docker run --rm -p 127.0.0.1:8501:8501 reposcout:local
```

The responsive layout was tested at 25 widths from 320 to 1,440 pixels across Discover and Compare in both light and dark modes. Narrow screens place navigation on a dedicated row and keep horizontal scrolling inside the comparison table.

CI uses mocked HTTP responses. The container runs as a non-root user. To pass a token, add `--env-file .env` before the image name. A disposable container loses its SQLite file on removal.

For [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), connect the published repository, select the main branch and `app/streamlit_app.py`, and choose Python 3.12. Set any token in the host’s secrets panel. The root [requirements file](requirements.txt) installs the package in editable mode so changes in src are picked up on redeploy. See [dependency setup](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).

### Vercel demo

Run `python3 deploy/stage.py` from the repository root, then run `vercel deploy --prod --project reposcout-sohail` from `build/vercel` in the linked Vercel account. Rebuild the staging directory before each release. The public page bundles the example report and shares the Streamlit UI. Searches POST to a Flask function that uses the same ranking pipeline. The SQLite cache in /tmp is temporary and local to each instance.

Set GITHUB_TOKEN in the Vercel production environment and redeploy for authenticated GitHub quotas. Without a token, the demo uses anonymous GitHub access. The example report, saved items, comparison and export remain available when the quota runs out.
