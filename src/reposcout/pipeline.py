from datetime import UTC, datetime

from .config import CONFIG, token
from .enrich import readme
from .github_client import AuthError, GitHub, GitHubAPIError, RateLimitExceeded
from .models import Repo
from .query_builder import normalize_owner, queries, terms
from .scoring import prescore, rank


def eligible(row: dict) -> bool:
    return bool(row.get("pushed_at")) and not (
        any(
            row.get(key)
            for key in ("private", "archived", "fork", "mirror_url", "disabled")
        )
        or CONFIG["exclude_templates"]
        and row.get("is_template")
        or CONFIG["exclude_lists"]
        and row["full_name"].split("/")[-1].lower().startswith("awesome-")
    )


def run(text: str, client: GitHub, top: int = 5, **filters) -> dict:
    now = datetime.now(UTC)
    owner = normalize_owner(filters.get("owner", ""))
    words = terms(text) if text.strip() or not owner else []
    variants = queries(text, **filters)
    pool = {}
    warnings = []
    start = client.calls
    incomplete = client.incomplete
    for query in variants:
        try:
            rows = client.search(query.q, query.per_page)
        except RateLimitExceeded as exc:
            if not pool:
                raise
            warnings.append(str(exc) + " Using partial results.")
            break
        for row in rows:
            if eligible(row) and (
                not owner or row["full_name"].split("/")[0].lower() == owner
            ):
                pool.setdefault(row["full_name"].lower(), Repo.parse(row))
    if client.incomplete > incomplete:
        warnings.append(
            "GitHub timed out on part of the search. Results may be incomplete."
        )
    shortlist = sorted(
        pool.values(), key=lambda r: prescore(r, words, now), reverse=True
    )[: CONFIG["pool"]]
    skipped = 0
    reset = None
    for repo in shortlist:
        try:
            repo.readme_excerpt = readme(client, repo.full_name)
        except RateLimitExceeded as exc:
            skipped += 1
            reset = exc.reset
        except AuthError:
            raise
        except GitHubAPIError:
            warnings.append(f"Could not read {repo.full_name}. Using its metadata.")
            if len(warnings) >= 3:
                warnings.append("Stopped README requests after repeated failures.")
                break
    if skipped:
        warnings.append(
            f"GitHub’s README limit was reached. {skipped} of {len(shortlist)} projects were evaluated using metadata alone because of the limit. "
            + str(RateLimitExceeded(reset))
        )
    items = rank(shortlist, words, now)
    return dict(
        query=(text.strip() + " @" + owner).strip() if owner else text,
        owner=owner,
        task=text,
        terms=words,
        queries=[q.q for q in variants],
        candidates=len(pool),
        readme_reset=reset,
        indexed=sum(bool(r.readme_excerpt) for r in shortlist),
        calls=client.calls - start,
        asof=now.isoformat(),
        warnings=warnings,
        items=[item.model_dump(mode="json") for item in items[:top]],
    )


def search(text: str, top: int = 5, credential: str = "", **filters) -> dict:
    client = GitHub(credential or token(), retries=0, cache_path="reposcout.sqlite")
    try:
        return run(text, client, top, **filters)
    finally:
        client.close()
