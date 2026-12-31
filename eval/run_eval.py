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
    parser.add_argument(
        "--output-dir", type=Path, default=HERE, help="Directory for rankings and audit"
    )
    args = parser.parse_args()
    limit, output = args.limit, args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    client = GitHub(token(), cache_path="reposcout.sqlite", retries=0)
    rows = []
    audits = []
    try:
        for case in yaml.safe_load((HERE / "workloads.yaml").read_text())[:limit]:
            task, labels = case["task"], case["relevant"]
            before = client.incomplete
            start_calls = client.calls
            baseline = [
                r["full_name"] for r in client.search(task, 5) if not r.get("private")
            ]
            if client.incomplete > before:
                raise RuntimeError("Incomplete baseline search")
            stages = {}
            report = run(task, client, audit=stages)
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
            references = {name.lower() for name in labels}
            audits.append(
                dict(
                    task=task,
                    reference_count=len(references),
                    eligible_candidates=report["candidates"],
                    reference_in_pool=sorted(references.intersection(stages["pool"])),
                    reference_in_shortlist=sorted(
                        references.intersection(stages["shortlist"])
                    ),
                    shortlisted=len(stages["shortlist"]),
                    indexed=report["indexed"],
                    api_calls_including_baseline=client.calls - start_calls,
                    github_hits=round(rows[-1]["baseline_p5"] * 5),
                    reposcout_hits=round(rows[-1]["scout_p5"] * 5),
                    queries=report["queries"],
                )
            )
            print(task, rows[-1]["baseline_p5"], rows[-1]["scout_p5"], flush=True)
    finally:
        client.close()
    if limit == 10:
        (output / "retrieval-audit.json").write_text(
            json.dumps(audits, indent=2) + "\n"
        )
    path = output / ("results.json" if limit == 10 else "sample.json")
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
