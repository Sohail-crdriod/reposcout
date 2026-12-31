from datetime import datetime

from pydantic import BaseModel, Field


class Repo(BaseModel):
    full_name: str = Field(pattern=r"^[\w.-]+/[\w.-]+$")
    html_url: str
    description: str | None = None
    stars: int
    forks: int = 0
    open_issues: int = 0
    language: str | None = None
    topics: list[str] = []
    license: str | None = None
    archived: bool = False
    fork: bool = False
    created_at: datetime | None = None
    pushed_at: datetime
    size_kb: int | None = None
    empty: bool = False
    readme_excerpt: str = Field(default="", exclude=True)

    @classmethod
    def parse(cls, r: dict):
        lic = (r.get("license") or {}).get("spdx_id")
        return cls(
            **{
                k: r[k]
                for k in (
                    "full_name",
                    "html_url",
                    "description",
                    "language",
                    "topics",
                    "created_at",
                    "pushed_at",
                    "archived",
                    "fork",
                )
                if k in r
            },
            license=None if lic == "NOASSERTION" else lic,
            stars=r["stargazers_count"],
            forks=r.get("forks_count", 0),
            open_issues=r.get("open_issues_count", 0),
            size_kb=r.get("size"),
        )


class ScoreBreakdown(BaseModel):
    relevance: float
    popularity: float
    freshness: float
    quality: float
    final: float
    matched_terms: list[str]
    why: str
    penalty: float = 0


class Recommendation(BaseModel):
    repo: Repo
    score: ScoreBreakdown
    rank: int = 0
