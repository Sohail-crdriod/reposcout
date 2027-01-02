import os

from flask import Flask, request
from pydantic import BaseModel, Field, ValidationError

from reposcout.github_client import GitHub, GitHubAPIError
from reposcout.pipeline import run

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096


class Filters(BaseModel):
    text: str = Field(max_length=300)
    owner: str = Field(default="", max_length=100)
    language: str = Field(default="", max_length=24)
    days: int = 730
    stars: int = 10


@app.post("/api/search")
def search():
    try:
        args = Filters.model_validate(request.get_json(silent=True))
    except ValidationError:
        return {"error": "Check the search terms and filters."}, 400
    if args.days not in (30, 180, 365, 730, 3650) or args.stars not in (
        0,
        10,
        100,
        1000,
        5000,
    ):
        return {"error": "Check the filters."}, 400
    owner = args.owner.strip()
    if not (args.text.strip() or owner):
        return {"error": "Enter a task or a GitHub username."}, 400

    client = GitHub(
        os.getenv("GITHUB_TOKEN", ""), retries=0, cache_path="/tmp/reposcout.sqlite"
    )
    try:
        if len(owner.split()) > 1:
            return {"matches": {"name": owner, "logins": client.accounts(owner)}}
        return {"report": run(client=client, top=20, **args.model_dump())}
    except (GitHubAPIError, ValueError) as exc:
        return {"error": str(exc)}, 400
    finally:
        client.close()
