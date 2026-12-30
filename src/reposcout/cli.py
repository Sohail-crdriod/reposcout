from pathlib import Path

import typer

from .config import CONFIG
from .export import render
from .github_client import GitHubAPIError
from .pipeline import search


def command(
    workload: str,
    top: int = typer.Option(5, min=1, max=30),
    language: str = "",
    stars: int = typer.Option(CONFIG["stars"], min=0),
    days: int = typer.Option(CONFIG["days"], min=1, max=36500),
    output: Path | None = None,
):
    try:
        report = search(workload, top, language=language, stars=stars, days=days)
    except (GitHubAPIError, ValueError) as e:
        typer.echo(str(e), err=True)
        raise typer.Exit(1)
    content = render(report, "json" if output and output.suffix == ".json" else "md")
    if output:
        output.write_text(content)
    else:
        typer.echo(content)


def main():
    typer.run(command)
