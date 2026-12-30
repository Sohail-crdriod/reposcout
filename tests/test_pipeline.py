import httpx

from reposcout.export import render
from reposcout.pipeline import GitHub, run


def test_pipeline(monkeypatch):
    monkeypatch.setattr("reposcout.github_client.time.sleep", lambda t: None)
    row = dict(
        full_name="a/docker",
        html_url="https://github.com/a/docker",
        stargazers_count=200,
        pushed_at="2025-01-01T00:00:00Z",
    )

    def reply(request):
        if request.url.path.endswith("readme"):
            return httpx.Response(404)
        return httpx.Response(
            200,
            json={
                "items": [row, row, {**row, "private": True, "full_name": "b/docker"}]
            },
        )

    report = run("docker", GitHub(transport=httpx.MockTransport(reply)))
    assert report["candidates"] == 1 and report["indexed"] == 0
    for fmt in ["json", "md"]:
        assert "a/docker" in render(report, fmt)


def test_readme_and_cache(tmp_path, monkeypatch):
    from reposcout import pipeline

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("reposcout.github_client.time.sleep", lambda t: None)
    row = dict(
        full_name="team/redis",
        html_url="https://github.com/team/redis",
        stargazers_count=500,
        pushed_at="2026-01-01T00:00:00Z",
    )

    def reply(request):
        if request.url.path.endswith("readme"):
            assert "raw" in request.headers["accept"]
            return httpx.Response(
                200,
                text="<p>Redis</p> ![kafka](badge) [queues](link)"
                + " " * 8000
                + "postgres",
            )
        return httpx.Response(200, json={"items": [row]})

    monkeypatch.setattr(
        pipeline,
        "GitHub",
        lambda *args, **kw: GitHub(transport=httpx.MockTransport(reply), **kw),
    )
    result = pipeline.search("redis queues kafka postgres")
    assert result["indexed"] == 1
    assert result["items"][0]["score"]["matched_terms"] == ["redis", "queues"]
    assert "readme_excerpt" not in result["items"][0]["repo"]
    assert pipeline.search("redis queues kafka postgres")["calls"] == 0


def test_degraded(monkeypatch):
    monkeypatch.setattr("reposcout.github_client.time.sleep", lambda t: None)
    row = dict(
        full_name="a/docker",
        html_url="https://github.com/a/docker",
        stargazers_count=200,
        pushed_at="2025-01-01T00:00:00Z",
    )

    def reply(request):
        if request.url.path.endswith("readme"):
            return httpx.Response(429)
        return httpx.Response(200, json={"items": [row], "incomplete_results": True})

    report = run("docker", GitHub(transport=httpx.MockTransport(reply), retries=0))
    assert len(report["warnings"]) == 2 and len(report["items"]) == 1


def test_exclusions():
    from reposcout.pipeline import eligible

    for key in ["fork", "archived", "private", "disabled", "mirror_url", "is_template"]:
        assert not eligible({"pushed_at": "x", key: True, "full_name": "a/b"})
    assert not eligible({"pushed_at": "x", "full_name": "team/awesome-python"})


def test_quota_still_uses_cached_readmes(tmp_path, monkeypatch):
    monkeypatch.setattr("reposcout.github_client.time.sleep", lambda t: None)
    rows = [
        dict(
            full_name=f"{name}/docker",
            html_url=f"https://github.com/{name}/docker",
            stargazers_count=1000 - i * 100,
            pushed_at="2025-01-01T00:00:00Z",
        )
        for i, name in enumerate("abc")
    ]

    def reply(request):
        if request.url.path.endswith("readme"):
            if "/c/" in request.url.path:
                return httpx.Response(200, text="docker")
            assert "/a/" in request.url.path
            return httpx.Response(429, headers={"retry-after": "240"})
        return httpx.Response(200, json={"items": rows})

    client = GitHub(
        transport=httpx.MockTransport(reply), retries=0, cache_path=tmp_path / "db"
    )
    client.get("https://api.github.com/repos/c/docker/readme", raw=True)
    result = run("docker", client)
    assert result["indexed"] == 1
    assert "2 of 3" in result["warnings"][0] and result["readme_reset"]
    assert result["calls"] == len(result["queries"]) + 1
    client.close()


def test_owner_only(monkeypatch):
    monkeypatch.setattr("reposcout.github_client.time.sleep", lambda _: None)

    def reply(request):
        if request.url.path.endswith("readme"):
            return httpx.Response(404)
        assert "user:octocat" in request.url.params["q"]
        return httpx.Response(
            200,
            json={
                "items": [
                    dict(
                        full_name=name + "/demo",
                        html_url="https://github.com/" + name + "/demo",
                        stargazers_count=1,
                        pushed_at="2026-01-01T00:00:00Z",
                    )
                    for name in ["Octocat", "other"]
                ]
            },
        )

    report = run(
        "", GitHub(transport=httpx.MockTransport(reply)), owner="@Octocat", stars=0
    )
    assert report["query"] == "@octocat" and report["candidates"] == 1
    assert report["items"][0]["score"]["matched_terms"] == []
    assert 0 < report["items"][0]["score"]["final"] < 1


def test_task_search_without_owner_and_scaffolding(monkeypatch):
    monkeypatch.setattr("reposcout.github_client.time.sleep", lambda t: None)

    def reply(request):
        if request.url.path.endswith("readme"):
            return httpx.Response(404)
        assert "user:" not in request.url.params["q"]
        row = dict(
            full_name="demo/fastapi",
            html_url="https://github.com/demo/fastapi",
            stargazers_count=200,
            pushed_at="2026-01-01T00:00:00Z",
            is_template=True,
        )
        return httpx.Response(200, json={"items": [row, row]})

    c = GitHub(transport=httpx.MockTransport(reply))
    assert not run("fastapi", c, owner="")["items"]
    trace = {}
    report = run("Build a FastAPI service", c, audit=trace)
    assert trace["pool"] == trace["shortlist"] == ["demo/fastapi"]
    assert f"{len(report['queries'])} searches" in report["items"][0]["score"]["why"]
