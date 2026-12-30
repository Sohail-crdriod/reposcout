"""Run from the repository root after installing the package."""

import argparse
import json
from pathlib import Path

import yaml

from reposcout.config import token
from reposcout.github_client import GitHub
from reposcout.pipeline import run

HERE = Path(__file__).parent


def precision(names: list[str], labels: list[str]) -> float:
    return (
        len(set(n.casefold() for n in names[:5]) & set(n.casefold() for n in labels))
        / 5
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=10, choices=range(1, 11))
    limit = parser.parse_args().limit
    client = GitHub(token(), cache_path="reposcout.sqlite", retries=0)
    rows = []
    try:
        for case in yaml.safe_load((HERE / "workloads.yaml").read_text())[:limit]:
            task, labels = case["task"], case["relevant"]
            baseline = [
                r["full_name"] for r in client.search(task, 5) if not r.get("private")
            ]
            report = run(task, client)
            if report["warnings"]:
                raise RuntimeError(report["warnings"])
            ranked = [item["repo"]["full_name"] for item in report["items"]]
            rows.append(
                dict(
                    task=task,
                    asof=report["asof"],
                    github=baseline,
                    reposcout=ranked,
                    baseline_p5=precision(baseline, labels),
                    scout_p5=precision(ranked, labels),
                )
            )
            print(task, rows[-1]["baseline_p5"], rows[-1]["scout_p5"], flush=True)
    finally:
        client.close()
    path = HERE / ("results.json" if limit == 10 else "pilot.json")
    path.write_text(json.dumps(rows, indent=2) + "\n")
    print("| Task | GitHub P@5 | RepoScout P@5 |\n|---|---:|---:|")
    for r in rows:
        print(f"| {r['task']} | {r['baseline_p5']:.2f} | {r['scout_p5']:.2f} |")
    print(
        "| Mean | "
        + " | ".join(
            f"{sum(r[k] for r in rows) / len(rows):.2f}"
            for k in ("baseline_p5", "scout_p5")
        )
        + " |"
    )


if __name__ == "__main__":
    main()
