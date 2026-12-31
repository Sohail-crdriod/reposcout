"""Check the saved rankings against the labels and compare all runs offline."""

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


RUNS = {
    "Initial": HERE / "before",
    "Previous": HERE / "previous",
    "Control": HERE / "control",
    "Latest": HERE,
}


def main():
    cases = yaml.safe_load((HERE / "workloads.yaml").read_text())
    runs = {name: load_run(path, cases) for name, path in RUNS.items()}
    print("| Task | Initial | Previous | Control | Latest | GitHub (latest) |")
    print("|---|---:|---:|---:|---:|---:|")
    for case in cases:
        task = case["task"]
        rows = [run["scores"][task] for run in runs.values()]
        if (
            runs["Control"]["scores"][task]["github"]
            != runs["Latest"]["scores"][task]["github"]
        ):
            raise ValueError(f"Different control and latest baselines for {task}")
        values = [r["scout_p5"] for r in rows] + [rows[-1]["baseline_p5"]]
        print(f"| {task} | " + " | ".join(f"{v:.0%}" for v in values) + " |")
    slots = 5 * len(cases)
    means = [run["totals"]["hits"] / slots for run in runs.values()]
    means.append(runs["Latest"]["totals"]["github"] / slots)
    print("| **Mean** | " + " | ".join(f"**{m:.0%}**" for m in means) + " |")
    for name, run in runs.items():
        print(name, run["totals"])


if __name__ == "__main__":
    main()
