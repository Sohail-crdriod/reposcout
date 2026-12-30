import json
from pathlib import Path

import typer
from typer.testing import CliRunner

from reposcout import cli
from reposcout.config import token


def test_token(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    assert token() == ""
    Path(".env").write_text('GITHUB_TOKEN="file"')
    assert token() == "file"
    monkeypatch.setenv("GITHUB_TOKEN", "environment")
    assert token() == "environment"


def test_cli(monkeypatch, tmp_path):
    app = typer.Typer()
    app.command()(cli.command)
    runner = CliRunner()

    def fake(workload, top, **kwargs):
        if workload == "invalid":
            raise ValueError("Try again")
        return {"query": workload, "warnings": [], "items": []}

    monkeypatch.setattr(cli, "search", fake)
    path = tmp_path / "out.json"
    assert runner.invoke(app, ["redis", "--output", str(path)]).exit_code == 0
    assert json.loads(path.read_text())["query"] == "redis"
    assert "RepoScout" in runner.invoke(app, ["redis"]).stdout
    assert runner.invoke(app, ["invalid"]).exit_code == 1
    assert runner.invoke(app, ["redis", "--top", "31"]).exit_code == 2
