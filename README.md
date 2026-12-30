# RepoScout

[![CI](https://github.com/Sohail-crdriod/reposcout/actions/workflows/ci.yml/badge.svg)](https://github.com/Sohail-crdriod/reposcout/actions/workflows/ci.yml)

Describe a development task, discover public GitHub projects to study and inspect why each one ranks. Start with five recommendations, expand to 10 or 20, compare three projects side by side and export a shortlist. The web app includes a real search snapshot for offline demos.

[Open the live app](https://reposcout.streamlit.app/) · [Architecture and interview guide](PROJECT_SPEC.md#implementation-and-interview-guide) · [Pilot evidence](eval/pilot.json) · [CI workflow](.github/workflows/ci.yml) · [MIT license](LICENSE)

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

Under **Filters → GitHub user**, enter a username with or without `@`. Leave the task empty to browse that account’s eligible public projects by popularity, freshness and quality, or add keywords for task-specific ranking. User searches include zero-star projects by default. The last-push window and other filters still apply.

### Credentials and data

- Anonymous public searches work without setup. For repeated searches, set `GITHUB_TOKEN` in the environment or a local `.env` file using [.env.example](.env.example). Use a fine-grained token restricted to public read access. Streamlit also accepts [.streamlit/secrets.toml](.streamlit/secrets.toml.example). Never commit credentials.
- Search phrases are sent to GitHub. The local SQLite file contains query URLs and public responses, including README text. Avoid confidential inputs. Shut down the app before deleting `reposcout.sqlite` to clear the cache. Saved projects and their search terms stay in browser local storage until removed or browser data is cleared.
- Each uncached task uses up to five searches and 30 README requests. Anonymous access is limited to 60 core requests per hour and 10 searches per minute. A cold query can take a minute. The web app caps submissions at 12 per session. A new session resets that cap. Add centralized quotas before exposing a shared token to unrestricted traffic. See [GitHub rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) and [repository search](https://docs.github.com/en/rest/search/search).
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

The score combines 55% relevance, 20% log-scaled popularity, 15% freshness and 10% documentation and metadata quality. Relevance blends BM25 with term coverage. The selection step discounts overlapping topics. Open **Why this score?** to see matching evidence and the diversity adjustment. Change [weights and cache settings](src/reposcout/data/config.toml) or [technology aliases](src/reposcout/data/tech_terms.yaml) and restart the process.

The system uses lexical matching. It can miss unfamiliar synonyms, rank incidental mentions highly or discard a relevant project during metadata filtering. Searches cover a bounded candidate pool and do not inspect implementation files. Scores depend on the current pool. Inspect the code, maintenance history and license before adopting a dependency.

## Evaluation

The [workloads](eval/workloads.yaml) contain ten developer tasks. The harness compares GitHub best match for each verbatim task with the end-to-end system. Precision@5 is the number of distinct matching repository names in the first five results divided by five.

| Pilot workload | GitHub P@5 | RepoScout P@5 |
|---|---:|---:|
| Kubernetes monitoring with Prometheus | 0.00 | 0.60 |

The pilot used one task and five reference repositories. The labels were chosen after viewing the RepoScout example. Unlisted results may be relevant. This checks the evaluation pipeline and cannot establish a general improvement. The remaining nine tasks have not been run. No weights were tuned on the pilot.

```bash
python eval/run_eval.py --limit 1
python eval/run_eval.py
```

The first command writes `eval/pilot.json`. The second prints the full table and mean, then records ranked names and scores in `eval/results.json`. Budget up to 300 README fetches plus search requests for a cold full run. Use public-read authentication for that run. The evaluator stops if GitHub provides a partial report. Previously cached successful requests can be reused.

## Tests and deployment

```bash
ruff check
ruff format --check
pytest --cov=reposcout --cov-report=term-missing
docker build -t reposcout:local .
docker run --rm -p 127.0.0.1:8501:8501 reposcout:local
```

CI uses mocked HTTP responses. The container runs as a non-root user. To pass a token, add `--env-file .env` before the image name. A disposable container loses its SQLite file on removal.

For [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), connect the published repository, select the main branch and `app/streamlit_app.py`, and choose Python 3.12. Set any token in the host’s secrets panel. The root [requirements file](requirements.txt) installs the package in editable mode so changes in src are picked up on redeploy. See [dependency setup](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).
