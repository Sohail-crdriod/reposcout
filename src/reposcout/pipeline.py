import re
from datetime import UTC, datetime

from .config import CONFIG, token
from .enrich import readme
from .github_client import AuthError, GitHub, GitHubAPIError, RateLimitExceeded
from .models import Repo
from .query_builder import normalize_owner, queries, terms
from .scoring import rank, select_candidates


def eligible(row: dict, *, include_templates: bool = False) -> bool:
    return bool(row.get("pushed_at")) and not (
        any(
            row.get(key)
            for key in ("private", "archived", "fork", "mirror_url", "disabled")
        )
        or not include_templates
        and CONFIG["exclude_templates"]
        and row.get("is_template")
        or CONFIG["exclude_lists"]
        and row["full_name"].split("/")[-1].lower().startswith("awesome-")
    )


def run(
    text: str, client: GitHub, top: int = 5, *, audit: dict | None = None, **filters
) -> dict:
    now = datetime.now(UTC)
    owner = normalize_owner(filters.get("owner", ""))
    words = terms(text) if text.strip() or not owner else []
    variants = queries(text, **filters)
    include_templates = bool(
        re.search(
            r"\b(build|create|template|starter|boilerplate|scaffold)\b", text, re.I
        )
    )
    pool = {}
    positions = {}
    warnings = []
    start = client.calls
    incomplete = client.incomplete
    for query in variants:
        try:
            rows = client.search(
                query.q, query.per_page, sort=query.sort, order=query.order
            )
        except RateLimitExceeded as exc:
            if not pool:
                raise
            warnings.append(str(exc) + " Using partial results.")
            break
        seen = set()
        for position, row in enumerate(rows, 1):
            if eligible(row, include_templates=include_templates) and (
                not owner or row["full_name"].split("/")[0].lower() == owner
            ):
                key = row["full_name"].lower()
                if key in seen:
                    continue
                seen.add(key)
                if key not in pool:
                    pool[key] = Repo.parse(row)
                    positions[key] = []
                positions[key].append(position)
    if client.incomplete > incomplete:
        warnings.append(
            "GitHub timed out on part of the search. Results may be incomplete."
        )
    shortlist = select_candidates(pool, positions, words, now, CONFIG["pool"])
    if audit is not None:
        audit.update(
            pool=list(pool), shortlist=[r.full_name.lower() for r in shortlist]
        )
    verified = []
    for repo in shortlist:
        if repo.size_kb == 0:
            try:
                repo.empty = client.is_empty(repo.full_name)
            except AuthError:
                raise
            except GitHubAPIError as exc:
                warnings.append(
                    f"Skipped {repo.full_name}. Could not verify commits. {exc}"
                )
                continue
        verified.append(repo)
    shortlist = verified
    skipped = 0
    reset = None
    for repo in shortlist:
        if repo.empty:
            continue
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
    items = rank(shortlist, words, now, positions)
    return dict(
        query=(text.strip() + " @" + owner).strip() if owner else text,
        owner=owner,
        task=text,
        terms=words,
        queries=[q.q + (f" [sort={q.sort}]" if q.sort else "") for q in variants],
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
