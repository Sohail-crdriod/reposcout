import json
from pathlib import Path

import streamlit as st

from reposcout.config import CONFIG
from reposcout.github_client import GitHub, GitHubAPIError
from reposcout.pipeline import search

ROOT = Path(__file__).parent
st.set_page_config(
    page_title="RepoScout · Discover GitHub repositories",
    layout="wide",
    page_icon=str(ROOT / "compass.png"),
)
st.html(
    "<style>header[data-testid=stHeader]{display:none}.stMainBlockContainer{padding:0!important;max-width:none!important}.stApp{background:var(--scout-page,#ffffff)}[data-stale=true]{opacity:1!important}</style>"
)
view = st.components.v2.component(
    "scout",
    html='<main id="scout"></main>',
    css=(ROOT / "style.css").read_text(),
    js=(ROOT / "view.js").read_text(),
)
state = st.session_state
if "report" not in state:
    state.report = json.loads((ROOT / "example.json").read_text())
    state.example = True
    state.count = 0
    state.error = ""
    state.version = 0


def submit():
    args = state.ui.search
    state.version += 1
    state.matches = None
    try:
        if state.count >= 12:
            raise ValueError(
                "Session limit reached. You can still browse and export saved results."
            )
        if len(args["text"]) > 300 or not (
            args["text"].strip() or args.get("owner", "").strip()
        ):
            raise ValueError("Enter a task of up to 300 characters.")
        if args["days"] not in (30, 180, 365, 730, 3650) or args["stars"] not in (
            0,
            10,
            100,
            1000,
            5000,
        ):
            raise ValueError("Check the filters.")
        state.count += 1
        try:
            credential = st.secrets.get("GITHUB_TOKEN", "")
        except FileNotFoundError:
            credential = ""
        owner = args.get("owner", "").strip()
        if len(owner.split()) > 1:
            client = GitHub(credential)
            try:
                logins = client.accounts(owner)
            finally:
                client.close()
            state.matches = {"name": owner, "logins": logins}
            state.error = ""
            return
        state.report = search(
            args["text"],
            20,
            credential,
            language=args["language"],
            owner=args.get("owner", ""),
            stars=args["stars"],
            days=args["days"],
        )
        state.example = False
        state.error = ""
    except (GitHubAPIError, ValueError) as exc:
        state.error = str(exc)
    except Exception:
        state.error = (
            "Search unavailable. Check the server configuration and try again."
        )


view(
    key="ui",
    data=dict(
        report=state.report,
        matches=state.get("matches"),
        example=state.example,
        error=state.error,
        version=state.version,
        weights=CONFIG["weights"],
    ),
    on_search_change=submit,
)
