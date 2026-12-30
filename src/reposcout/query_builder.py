import re
from dataclasses import dataclass
from datetime import date, timedelta

import yaml

from .config import CONFIG, DATA

TECH = yaml.safe_load((DATA / "tech_terms.yaml").read_text())
ALIASES = {alias: key for key, aliases in TECH.items() for alias in [key, *aliases]}
PATTERN = re.compile(
    r"(?<!\w)(?:"
    + "|".join(map(re.escape, sorted(ALIASES, key=len, reverse=True)))
    + r")(?!\w)"
)
STOP = set(
    "a an to the of use for with by or not and in on from my me that i we need want using can help how do you please build create make app application project find looking repositories repository repo repos is are it this as into".split()
)
LANGS = "python java go javascript typescript ruby rust".split()


@dataclass(frozen=True)
class SearchQuery:
    q: str
    sort: str | None = None
    order: str = "desc"
    per_page: int = 50


def tokens(text: str) -> list[str]:
    text = PATTERN.sub(lambda m: ALIASES[m[0]].replace(" ", "_"), text.lower())
    return [
        word.replace("_", " ")
        for word in re.findall(r"github_actions|[^\W_]+", text)
        if word not in STOP
    ]


def terms(text: str) -> list[str]:
    words = list(dict.fromkeys(w for w in tokens(text) if len(w) <= 35))
    if not words:
        raise ValueError("Describe a tool or task, such as Kubernetes monitoring.")
    return sorted(words, key=lambda w: w not in TECH)[:10]


def validate_query(q: str) -> bool:
    return 0 < len(q) <= 256 and len(re.findall(r"\b(?:AND|OR|NOT)\b", q)) <= 5


def normalize_owner(value: str) -> str:
    name = value.strip().removeprefix("@")
    if value.strip() and not re.fullmatch(
        r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?", name
    ):
        raise ValueError(
            "Enter a GitHub username such as octocat, without a URL or spaces."
        )
    return name.lower()


def queries(
    text: str,
    language: str = "",
    stars: int = CONFIG["stars"],
    days: int = CONFIG["days"],
    owner: str = "",
) -> list[SearchQuery]:
    owner = normalize_owner(owner)
    words = terms(text) if text.strip() or not owner else []
    if language and not re.fullmatch(r"[a-zA-Z0-9+#.-]{1,24}", language):
        raise ValueError("Invalid language")
    hint = next((w for w in words if w in LANGS), "")
    suffix = f" is:public archived:false fork:false stars:>={stars} pushed:>{date.today() - timedelta(days=days)}"
    if language:
        suffix += " language:" + language
    if owner:
        suffix += " user:" + owner
        if not words:
            return [SearchQuery(suffix.strip())]
    keys = [f'"{w}"' if " " in w else w for w in words]
    topics = " ".join("topic:" + w.replace(" ", "-") for w in words[:2])
    variants = [
        (" in:name,description,readme", keys[:6]),
        ("", [topics]),
        ("", keys[:2]),
        (" in:readme", keys[:1] + keys[2:3]),
    ]
    if hint and not language:
        variants.append(
            (" language:" + hint, [k for k in keys[:3] if k != hint] or [hint])
        )
    out = []
    for scope, parts in variants:
        while parts:
            q = " ".join(parts) + scope + suffix
            if validate_query(q):
                out.append(SearchQuery(q))
                break
            parts.pop()
    return list(dict.fromkeys(out))
