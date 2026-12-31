import logging
import time
from threading import Lock

import httpx

from .cache import Cache
from .config import CONFIG

BASE = "https://api.github.com"
_lock = Lock()
_last_search = -100.0


class GitHubAPIError(Exception):
    pass


class AuthError(GitHubAPIError):
    pass


class RateLimitExceeded(GitHubAPIError):
    def __init__(self, reset: float):
        self.reset = reset
        super().__init__(
            f"GitHub quota reached. Retry after {time.strftime('%H:%M:%S UTC', time.gmtime(reset))}."
        )


class GitHub:
    def __init__(
        self, token: str = "", retries: int = 2, transport=None, cache_path=None
    ):
        headers = {"User-Agent": "RepoScout/1.0", "X-GitHub-Api-Version": "2026-03-10"}
        if token:
            headers["Authorization"] = "Bearer " + token
        self.http = httpx.Client(headers=headers, timeout=12, transport=transport)
        self.interval = 2 if token else 6
        self.rate = {}
        self.retries = retries
        self.calls = 0
        self.incomplete = 0
        self.readme_reset = 0.0
        self.cache = Cache(cache_path) if cache_path else None

    def close(self):
        self.http.close()
        if self.cache:
            self.cache.db.close()

    def is_empty(self, name: str) -> bool:
        """GitHub rounds small repos down to 0 KB. Confirm before zeroing."""
        response = self.get(f"{BASE}/repos/{name}/commits?per_page=1", commits=True)
        if response.status_code == 409:
            return True
        return response.json() == []

    def get(
        self, url: str, raw: bool = False, *, commits: bool = False
    ) -> httpx.Response:
        global _last_search
        if not url.startswith(BASE + "/"):
            raise GitHubAPIError("Unexpected pagination host")
        headers = {
            "Accept": "application/vnd.github.raw+json"
            if raw
            else "application/vnd.github+json"
        }
        core = raw or commits
        key = "GET " + url + " " + headers["Accept"]
        row = self.cache.get(key) if self.cache and not commits else None
        if row:
            etag, body, stamp, link = row
            cached = httpx.Response(
                200, content=body, headers={"etag": etag, "link": link}
            )
            if time.time() - stamp < CONFIG["readme_ttl" if raw else "search_ttl"]:
                return cached
            if etag:
                headers["If-None-Match"] = etag
        if core and self.readme_reset > time.time():
            raise RateLimitExceeded(self.readme_reset)
        for attempt in range(self.retries + 1):
            with _lock:
                if not core:
                    time.sleep(max(0, self.interval + _last_search - time.monotonic()))
                    _last_search = time.monotonic()
                try:
                    self.calls += 1
                    response = self.http.get(url, headers=headers)
                except httpx.HTTPError:
                    raise GitHubAPIError(
                        "Cannot reach GitHub. Check connectivity and try again."
                    ) from None
            h = response.headers
            self.rate = {k: v for k, v in h.items() if k.startswith("x-ratelimit-")}
            code = response.status_code
            if code == 401:
                raise AuthError("GitHub rejected the configured token.")
            if code in (403, 429):
                wait = 60 * 2**attempt
                if "retry-after" in h:
                    wait = int(h["retry-after"])
                elif h.get("x-ratelimit-remaining") == "0" and "x-ratelimit-reset" in h:
                    wait = max(1, int(h["x-ratelimit-reset"]) - time.time())
                if attempt == self.retries:
                    reset = time.time() + wait
                    if core:
                        self.readme_reset = reset
                    raise RateLimitExceeded(reset)
                time.sleep(wait)
                continue
            if (
                commits
                and code == 409
                and "repository is empty" in response.text.lower()
            ):
                return response
            if raw and code == 404:
                return response
            if code == 304 and row:
                response = cached
            elif code != 200:
                raise GitHubAPIError(
                    f"GitHub returned HTTP {code}. Try a simpler search or retry later."
                )
            if self.cache and not commits:
                self.cache.put(key, response)
            return response

    def accounts(self, name: str) -> list[str]:
        name = " ".join(name.split())
        if not 2 <= len(name) <= 80 or any(
            not (c.isalnum() or c in " .’'-") for c in name
        ):
            raise ValueError("Use a GitHub handle or a full name such as Ada Lovelace.")
        params = {"q": f'"{name}" in:fullname type:user', "per_page": 30}
        response = self.get(str(httpx.URL(BASE + "/search/users", params=params)))
        return [item["login"] for item in response.json()["items"]]

    def search(
        self,
        q: str,
        per_page: int = 50,
        pages: int = 1,
        *,
        sort: str | None = None,
        order: str = "desc",
    ) -> list[dict]:
        params = {"per_page": per_page, "q": q}
        if sort:
            params.update(sort=sort, order=order)
        url = str(httpx.URL(BASE + "/search/repositories", params=params))
        items = []
        for _ in range(min(6, pages)):
            response = self.get(url)
            data = response.json()
            if data.get("incomplete_results"):
                self.incomplete += 1
                logging.getLogger(__name__).warning("GitHub returned partial results")
            items.extend(data["items"])
            url = response.links.get("next", {}).get("url")
            if not url:
                break
        return items
