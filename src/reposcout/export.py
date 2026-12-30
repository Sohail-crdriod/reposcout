import json


def render(report: dict, fmt: str) -> str:
    if fmt == "json":
        return json.dumps(report, indent=2)
    lines = ["# RepoScout", "", report["query"], "", *report["warnings"]]
    for item in report["items"]:
        r, s = item["repo"], item["score"]
        lines.extend(
            [
                f"## {item['rank']}. [{r['full_name']}]({r['html_url']})",
                f"{s['final']:.1%} match · {r['stars']:,} stars · {r['language'] or 'Unspecified'}",
                s["why"],
                "",
            ]
        )
    return "\n".join(lines)
