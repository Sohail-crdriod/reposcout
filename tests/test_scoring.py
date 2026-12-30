from datetime import UTC, datetime, timedelta

from reposcout.models import Repo
from reposcout.scoring import rank, signals


def test_rank():
    now = datetime(2025, 1, 1, tzinfo=UTC)
    repo = Repo(
        full_name="x/abc", html_url="", stars=50000, pushed_at=now - timedelta(days=365)
    )
    assert abs(signals(repo, now)["freshness"] - 0.5) < 0.01
    assert rank([repo], ["postgresql"], now) == []
    repo.readme_excerpt = "postgres"
    items = rank([repo, repo.model_copy(update={"stars": 1})], ["postgresql"], now)
    assert items[0].repo == repo and items[1].score.penalty > 0
    assert items[0].score.relevance == 1


def test_shortlist_reserves_space_for_high_ranking_sparse_metadata():
    from reposcout.scoring import prescore, select_candidates

    now = datetime(2026, 1, 1, tzinfo=UTC)
    base = Repo(full_name="abc/docker", html_url="", stars=1000, pushed_at=now)
    pool = {
        f"org/docker{i}": base.model_copy(
            update={"full_name": f"org/docker{i}", "description": "docker networking"}
        )
        for i in range(6)
    }
    positions = {k: [10, 20] for k in pool}
    sparse = base.model_copy(update={"full_name": "org/bridge", "stars": 2})
    pool[sparse.full_name] = sparse
    positions[sparse.full_name] = [1]
    words = ["docker", "networking"]
    assert prescore(base, words, now, [1, 2]) > prescore(base, words, now, [1])
    selected = select_candidates(pool, positions, words, now, 5)
    assert len(selected) == 5 and sparse in selected
