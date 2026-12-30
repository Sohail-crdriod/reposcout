"""Recompute the before/after comparison from saved rankings and labels, offline."""

import json
from pathlib import Path

import yaml

HERE = Path(__file__).parent


def load_run(folder: Path, cases: list[dict]) -> dict:
    def read(filename: str):
        return json.loads((folder / filename).read_text())

    rows = read("results.json")
    audit = read("retrieval-audit.json")
    stats = {"eligible": 0, "pool": 0, "shortlist": 0, "hits": 0, "github": 0}
    scores = {}
    for case, row, trace in zip(cases, rows, audit, strict=True):
        task = case["task"]
        labels = {name.casefold() for name in case["relevant"]}
        found = set(trace["reference_in_pool"])
        kept = set(trace["reference_in_shortlist"])
        if task != row["task"] or task != trace["task"] or not kept <= found <= labels:
            raise ValueError(f"Audit mismatch for {task}")
        stats["eligible"] += trace["eligible_candidates"]
        stats["pool"] += len(found)
        stats["shortlist"] += len(kept)
        for source, key, metric in [
            ("github", "github", "baseline_p5"),
            ("reposcout", "hits", "scout_p5"),
        ]:
            names = {name.casefold() for name in row[source]}
            hits = labels & names
            if (
                len(names) != len(row[source])
                or len(names) > 5
                or len(hits) / 5 != row[metric]
                or len(hits) != trace[source + "_hits"]
            ):
                raise ValueError(f"Score mismatch for {source} on {task}")
            if source == "reposcout" and not hits <= kept:
                raise ValueError(f"Shortlist mismatch for {task}")
            stats[key] += len(hits)
        scores[task] = row
    return dict(scores=scores, totals=stats)


def main():
    cases = yaml.safe_load((HERE / "workloads.yaml").read_text())
    old = load_run(HERE / "before", cases)
    new = load_run(HERE, cases)
    print("| Task | GitHub | Previous | Updated |")
    print("|---|---:|---:|---:|")
    for task, r in new["scores"].items():
        prev = old["scores"][task]
        if prev["github"] != r["github"]:
            print(f"GitHub results changed for {task}.")
        print(
            f"| {task} | {r['baseline_p5']:.2f} | {prev['scout_p5']:.2f} | {r['scout_p5']:.2f} |"
        )
    print("Previous", old["totals"])
    print("Updated", new["totals"])


if __name__ == "__main__":
    main()
