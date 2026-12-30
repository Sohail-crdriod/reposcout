import pytest

from reposcout.query_builder import queries, terms, validate_query


def test_terms():
    assert terms("deploy k8s with GitHub Actions and TF") == [
        "kubernetes",
        "github actions",
        "terraform",
        "deploy",
    ]
    assert any("language:python" in x.q for x in queries("python postgres"))
    assert all(
        validate_query(x.q) for x in queries(" ".join(str(x) * 30 for x in range(9)))
    )
    assert not validate_query("AND " * 6)
    with pytest.raises(ValueError):
        queries("!!!")


def test_owner():
    assert all("user:octocat" in q.q for q in queries("python", owner="@Octocat"))
    assert len(queries("", owner="abc-123")) == 1
    with pytest.raises(ValueError):
        queries("python", owner="foo org:bar")
    with pytest.raises(ValueError):
        queries("", owner="@")


def test_intent_expands_without_losing_filters():
    variants = queries(
        "HTTP router with middleware", owner="@Test-Owner", language="Go", stars=25
    )
    assert len(variants) == len(set(variants)) <= 6
    assert any("web framework" in v.q and v.sort == "stars" for v in variants)
    assert any("topic:http-router" in v.q for v in variants)
    for v in variants:
        assert validate_query(v.q)
        assert all(
            term in v.q
            for term in ("language:Go", "user:test-owner", "stars:>=25", "is:public")
        )
    assert all("user:" not in v.q for v in queries("react charts"))
    assert terms("SpringBoot with GitHub Actions") == ["spring boot", "github actions"]
