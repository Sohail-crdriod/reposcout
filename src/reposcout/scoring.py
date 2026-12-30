from datetime import datetime
from math import log1p

import bm25s

from .config import CONFIG as C
from .models import Recommendation, Repo, ScoreBreakdown
from .query_builder import LANGS, TECH, tokens


def document(r: Repo) -> list[str]:
    return tokens(
        " ".join(
            [
                r.full_name,
                *[r.full_name.split("/")[-1]] * 2,
                r.description or "",
                *r.topics,
                r.readme_excerpt,
            ]
        )
    ) or ["empty"]


def signals(r: Repo, now: datetime) -> dict[str, float]:
    months = max(0, (now - r.pushed_at).total_seconds() / 86400 / 30.44)
    return dict(
        popularity=min(1, log1p(r.stars) / log1p(C["star_cap"])),
        freshness=0.5 ** (months / 12),
        quality=sum(
            map(
                bool,
                [
                    r.license,
                    len(r.readme_excerpt) > 500,
                    r.topics,
                    r.size_kb > C["size_kb"],
                    r.description,
                ],
            )
        )
        / 5,
    )


def prescore(
    r: Repo, words: list[str], now: datetime, positions: list[int] | None = None
) -> float:
    """Use reciprocal rank fusion and metadata before making README calls."""
    factors = signals(r, now)
    if not words:
        return sum(factors.values())
    fields = set(document(r))
    if r.language:
        fields.update(tokens(r.language))
    weights = {w: 2 if w in TECH and w not in LANGS else 1 for w in words}
    coverage = sum(v for w, v in weights.items() if w in fields) / sum(weights.values())
    # Each list casts at most one vote, with rank 1 worth one full point.
    votes = sum(21 / (20 + position) for position in positions or [])
    agreement = votes / (1 + votes)
    return (
        0.36 * coverage
        + 0.29 * agreement
        + 0.25 * factors["popularity"]
        + 0.05 * factors["freshness"]
        + 0.05 * factors["quality"]
    )


def select_candidates(
    pool: dict[str, Repo],
    positions: dict[str, list[int]],
    words: list[str],
    now: datetime,
    limit: int,
) -> list[Repo]:
    def priority(key: str) -> float:
        return prescore(pool[key], words, now, positions[key])

    ordered = sorted(pool, key=priority, reverse=True)
    # Reserve some slots for high-ranked hits whose important terms may
    # only appear in the README. Keep the same overall enrichment budget.
    if not words or len(ordered) <= limit:
        return [pool[k] for k in ordered[:limit]]
    selected = ordered[: limit - limit // 5]
    rest = ordered[len(selected) :]
    rest.sort(key=lambda k: min(positions[k]))
    selected.extend(rest[: limit - len(selected)])
    return [pool[k] for k in selected]


def rank(
    repos: list[Repo],
    words: list[str],
    now: datetime,
    positions: dict[str, list[int]] | None = None,
) -> list[Recommendation]:
    if not repos:
        return []
    if not words:
        # Browsing an account has no free-text relevance signal.
        pool = []
        for repo in repos:
            factors = signals(repo, now)
            weights = C["weights"]
            total = sum(weights[k] for k in factors)
            final = sum(weights[k] * v for k, v in factors.items()) / total
            score = ScoreBreakdown(
                **factors,
                relevance=0,
                final=final,
                matched_terms=[],
                why="Owner search. Scored by popularity, freshness and quality only.",
            )
            pool.append(Recommendation(repo=repo, score=score))
        return diversify(pool)
    docs = [document(r) for r in repos]
    model = bm25s.BM25()
    model.index(docs, show_progress=False)
    raw = model.get_scores(words)
    low, high = float(min(raw)), float(max(raw))
    tech = set(words) & TECH.keys() or set(words)
    pool = []
    for r, doc, value in zip(repos, docs, raw):
        found = set(doc) & set(words)
        if not found:
            continue
        matched = [w for w in words if w in found]
        norm = (float(value) - low) / (high - low) if high > low else float(value > 0)
        factors = signals(r, now)
        ranks = (positions or {}).get(r.full_name.lower(), [])
        # Carry retrieval evidence into final selection. An unusually short
        # README or a frequently repeated keyword should not erase it.
        retrieval = max((11 / (10 + i) for i in ranks), default=norm)
        factors["relevance"] = (
            0.45 * norm + 0.30 * len(tech & found) / len(tech) + 0.25 * retrieval
        )
        final = sum(factors[k] * v for k, v in C["weights"].items())
        in_readme = set(tokens(r.readme_excerpt))
        evidence = [word for word in matched if word in in_readme]
        missing = [word for word in words if word not in found]
        why = "Matches " + ", ".join(matched) + "."
        if ranks:
            why += f" Appeared in {len(ranks)} searches, best position #{min(ranks)}."
        if evidence:
            why += " README mentions " + ", ".join(evidence) + "."
        else:
            why += " Matches come from project metadata."
        if missing:
            why += " No exact match for " + ", ".join(missing) + "."
        score = ScoreBreakdown(**factors, final=final, matched_terms=matched, why=why)
        pool.append(Recommendation(repo=r, score=score))
    return diversify(pool)


def diversify(pool: list[Recommendation]) -> list[Recommendation]:
    result = []

    def features(item):
        return set(item.repo.topics) | set(item.score.matched_terms)

    while pool:
        best = max(pool, key=lambda x: x.score.final - x.score.penalty)
        pool.remove(best)
        result.append(best)
        best.rank = len(result)
        a = features(best)
        for item in pool:
            b = features(item)
            item.score.penalty = max(
                item.score.penalty, C["diversity"] * len(a & b) / max(1, len(a | b))
            )
    return result
