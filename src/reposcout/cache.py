import sqlite3
import time

import httpx


class Cache:
    def __init__(self, path: str):
        self.db = sqlite3.connect(path)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS responses(key TEXT PRIMARY KEY,etag TEXT,body BLOB,fetched_at REAL,link TEXT)"
        )

    def get(self, key: str):
        return self.db.execute(
            "SELECT etag,body,fetched_at,link FROM responses WHERE key=?", (key,)
        ).fetchone()

    def put(self, key: str, response: httpx.Response):
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO responses VALUES(?,?,?,?,?)",
                (
                    key,
                    response.headers.get("etag", ""),
                    response.content,
                    time.time(),
                    response.headers.get("link", ""),
                ),
            )
