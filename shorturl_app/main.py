import os
import sqlite3
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

DB_PATH = os.getenv("DATABASE_PATH", "shorturl.db")

app = FastAPI(title="Short URL Service")


def current_time() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables() -> None:
    conn = connect()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS links (
            short_id TEXT PRIMARY KEY,
            full_url TEXT NOT NULL,
            created_at TEXT NOT NULL,
            clicks INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()
    conn.close()


create_tables()


class ShortenRequest(BaseModel):
    url: str


def make_short_url(request: Request, short_id: str) -> str:
    return str(request.base_url).rstrip("/") + "/" + short_id


@app.post("/shorten", status_code=201)
def shorten_url(data: ShortenRequest, request: Request):
    full_url = data.url.strip()
    if not full_url.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=400,
            detail="Нужен полный URL, начинающийся с http:// или https://",
        )

    conn = connect()
    while True:
        short_id = uuid.uuid4().hex[:6]
        row = conn.execute("SELECT 1 FROM links WHERE short_id = ?", (short_id,)).fetchone()
        if row is None:
            break

    conn.execute(
        "INSERT INTO links (short_id, full_url, created_at) VALUES (?, ?, ?)",
        (short_id, full_url, current_time()),
    )
    conn.commit()
    conn.close()

    return {
        "short_id": short_id,
        "short_url": make_short_url(request, short_id),
        "full_url": full_url,
    }


@app.get("/stats/{short_id}")
def link_stats(short_id: str, request: Request):
    conn = connect()
    row = conn.execute("SELECT * FROM links WHERE short_id = ?", (short_id,)).fetchone()
    conn.close()

    if row is None:
        raise HTTPException(status_code=404, detail="Ссылка не найдена")

    return {
        "short_id": row["short_id"],
        "short_url": make_short_url(request, short_id),
        "full_url": row["full_url"],
        "clicks": row["clicks"],
        "created_at": row["created_at"],
    }


@app.get("/{short_id}")
def redirect_to_url(short_id: str):
    conn = connect()
    row = conn.execute("SELECT full_url FROM links WHERE short_id = ?", (short_id,)).fetchone()
    if row is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Ссылка не найдена")

    conn.execute("UPDATE links SET clicks = clicks + 1 WHERE short_id = ?", (short_id,))
    conn.commit()
    conn.close()

    return RedirectResponse(row["full_url"])
