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
