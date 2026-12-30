import re

from .github_client import BASE, GitHub


def readme(client: GitHub, name: str) -> str:
    response = client.get(f"{BASE}/repos/{name}/readme", raw=True)
    if response.status_code == 404:
        return ""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>", " ", response.text[:8000])
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
