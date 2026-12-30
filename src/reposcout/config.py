import os
import tomllib
from pathlib import Path

DATA = Path(__file__).parent / "data"
CONFIG = tomllib.loads((DATA / "config.toml").read_text())


def token() -> str:
    if "GITHUB_TOKEN" in os.environ:
        return os.environ["GITHUB_TOKEN"].strip()
    if Path(".env").exists():
        for line in Path(".env").read_text().splitlines():
            if line.startswith("GITHUB_TOKEN="):
                return line[13:].strip().strip("'\"")
    return ""
