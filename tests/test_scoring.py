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
