import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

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
LANGS = "python java go javascript typescript ruby rust php kotlin swift".split()
INTENTS = yaml.safe_load((DATA / "intent_terms.yaml").read_text())
PHRASES = yaml.safe_load((DATA / "related_phrases.yaml").read_text())


def contains_phrase(text: str, phrase: str) -> bool:
    return " " + " ".join(tokens(phrase)) + " " in text


def related_phrases(words: list[str]) -> list[str]:
    text = " " + " ".join(words) + " "
    for group in PHRASES:
        if any(contains_phrase(text, phrase) for phrase in group):
            return [phrase for phrase in group if not contains_phrase(text, phrase)]
    return []


def intent_phrase(text: str) -> tuple[str, str]:
    phrase = " " + " ".join(tokens(text)) + " "
    return next(
        (tuple(alt) for key, alt in INTENTS.items() if f" {key} " in phrase), ("", "")
    )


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
        for word in re.findall(r"github_actions|spring_boot|[^\W_]+", text)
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
    suffix = f" is:public archived:false fork:false stars:>={stars} pushed:>{datetime.now(UTC).date() - timedelta(days=days)}"
    if language:
        suffix += " language:" + language
    if owner:
        suffix += " user:" + owner
        if not words:
            return [SearchQuery(suffix.strip())]
    keys = [f'"{w}"' if " " in w else w for w in words]
    topics = " ".join("topic:" + w.replace(" ", "-") for w in words[:2])
    out = []

    def add(parts: list[str], scope: str = "", sort: str | None = None):
        # Drop trailing keywords before ever dropping an explicit filter.
        for end in range(len(parts), 0, -1):
            q = " ".join(parts[:end]) + scope + suffix
            if validate_query(q):
                query = SearchQuery(q, sort=sort)
                if query not in out:
                    out.append(query)
                break

    scope = " language:" + hint if hint and not language else ""
    phrase, topic = intent_phrase(text)
    add(keys[:6], " in:name,description,readme")
    add([topics])
    add(keys[:2])
    if scope:
        add([k for k in keys[:3] if k != hint] or [hint], scope)
    else:
        add(keys[:1] + keys[2:3], " in:readme")

    # Broaden vocabulary independently of the full task. A scoped search
    # uses language as a qualifier instead of demanding it in the name.
    if phrase:
        anchor = [] if hint or words[0] not in TECH else keys[:1]
        add(list(dict.fromkeys(anchor + phrase.split())), scope, "stars")
        add(["topic:" + topic], scope, "stars")
    else:
        aliases = TECH.get(words[1], []) if len(words) > 1 else []
        if aliases:
            add([keys[0], aliases[0]], " in:name,description", "stars")
        else:
            add(keys[:2], " in:name,description", "stars")
        if len(keys) > 2 and words[2] in TECH:
            add(keys[1:3], " in:name,description", "stars")
        else:
            add(keys[:1], " in:name,description", "stars")
    if len(out) < 6 and hint:
        add(keys[:1] + keys[2:3], " in:readme")
    # Reuse the last slots instead of increasing the GitHub search budget.
    related = related_phrases(words)
    if related:
        out = out[:4]
        for alternative in related[:2]:
            add([f'"{alternative}"'], " in:name,description,readme" + scope, "stars")
    return out[:6]
