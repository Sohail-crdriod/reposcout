import httpx
import pytest

from reposcout.github_client import (
    BASE,
    AuthError,
    GitHub,
    GitHubAPIError,
    RateLimitExceeded,
)


@pytest.fixture
def waits(monkeypatch):
    calls = []
    monkeypatch.setattr("reposcout.github_client.time.sleep", calls.append)
    monkeypatch.setattr("reposcout.github_client.time.time", lambda: 100)
    return calls


def client(*responses, **kw):
    seq = iter(responses)
    return GitHub(transport=httpx.MockTransport(lambda r: next(seq)), **kw)


@pytest.mark.parametrize(
    "code,h,delay",
    [
        (403, {"retry-after": "3"}, 3),
        (403, {"x-ratelimit-remaining": "0", "x-ratelimit-reset": "110"}, 10),
        (429, {}, 60),
    ],
)
def test_delay(code, h, delay, waits):
    c = client(httpx.Response(code, headers=h), httpx.Response(200))
    c.get(BASE + "/readme", True)
    assert waits == [delay]


def test_limit(waits):
    with pytest.raises(RateLimitExceeded):
        client(*[httpx.Response(429) for _ in range(3)]).get(BASE + "/readme", True)
    assert waits == [60, 120]


def test_pages(waits):
    c = client(
        httpx.Response(
            200,
            json={"items": [1], "incomplete_results": True},
            headers={"Link": f'<{BASE}/second>; rel="next"'},
        ),
        httpx.Response(200, json={"items": [2]}),
    )
    assert c.search("x", pages=3) == [1, 2]
    with pytest.raises(GitHubAPIError):
        c.get("https://other.example/")
    with pytest.raises(AuthError):
        client(httpx.Response(401), token="test").search("x")


def test_cache(tmp_path, waits):
    def handle(r):
        if "if-none-match" in r.headers:
            assert r.headers["if-none-match"] == "v1"
            return httpx.Response(304)
        return httpx.Response(200, json={"items": [1]}, headers={"etag": "v1"})

    c = GitHub(transport=httpx.MockTransport(handle), cache_path=tmp_path / "db")
    assert c.search("test") == c.search("test") == [1]
    assert c.calls == 1
    c.cache.db.execute("UPDATE responses SET fetched_at=-999999")
    assert c.search("test") == c.search("test") == [1]
    assert c.calls == 2
    c.close()


def test_sort_is_part_of_cache_key(tmp_path, waits):
    def handler(req):
        return httpx.Response(200, json={"items": [req.url.params.get("sort", "best")]})

    c = GitHub(transport=httpx.MockTransport(handler), cache_path=tmp_path / "db")
    assert c.search("test") == ["best"]
    assert c.search("test", sort="stars") == ["stars"]
    assert c.search("test") == ["best"]
    assert c.calls == 2
    c.close()


def test_full_name_lookup(waits):
    def respond(request):
        assert request.url.path == "/search/users"
        assert request.url.params["q"] == '"Ada Lovelace" in:fullname type:user'
        return httpx.Response(
            200, json={"items": [{"login": "ada1"}, {"login": "ada2"}]}
        )

    c = GitHub(transport=httpx.MockTransport(respond))
    assert c.accounts(" Ada   Lovelace ") == ["ada1", "ada2"]
    with pytest.raises(ValueError):
        c.accounts("Ada org:example")
    assert c.calls == 1
    c.close()
