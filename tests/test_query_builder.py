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
