"""Persistent score storage: PostgreSQL in production, SQLite for local tests."""
import os
import sqlite3
from pathlib import Path


def _connect():
    url = os.getenv("DATABASE_URL", "").strip()
    if url:
        if not url.startswith(("postgres://", "postgresql://")):
            raise ValueError("DATABASE_URL must be a PostgreSQL connection string")
        import psycopg
        return psycopg.connect(url, connect_timeout=5), True

    # SQLite is only for explicitly configured local/test runs. Never silently
    # fall back to an ephemeral filesystem database on production Functions.
    path = os.getenv("WGL_SQLITE_PATH", "").strip()
    if path:
        return sqlite3.connect(path), False
    raise RuntimeError("DATABASE_URL is required; SQLite requires explicit WGL_SQLITE_PATH")


def _sql(postgres, statement):
    return statement.replace("?", "%s") if postgres else statement


def record_score(player, points, category, answer):
    conn, postgres = _connect()
    try:
        cur = conn.cursor()
        if postgres:
            cur.execute("""CREATE TABLE IF NOT EXISTS player_scores (
                player TEXT PRIMARY KEY, points BIGINT NOT NULL DEFAULT 0,
                last_category TEXT NOT NULL DEFAULT '', last_answer TEXT NOT NULL DEFAULT '',
                updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        else:
            cur.execute("""CREATE TABLE IF NOT EXISTS player_scores (
                player TEXT PRIMARY KEY, points INTEGER NOT NULL DEFAULT 0,
                last_category TEXT NOT NULL DEFAULT '', last_answer TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        cur.execute(_sql(postgres, """INSERT INTO player_scores
            (player, points, last_category, last_answer, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(player) DO UPDATE SET
            points = player_scores.points + excluded.points,
            last_category = excluded.last_category,
            last_answer = excluded.last_answer,
            updated_at = CURRENT_TIMESTAMP"""), (player, points, category, answer))
        conn.commit()
    finally:
        conn.close()


def get_leaderboard(limit=20):
    conn, postgres = _connect()
    try:
        cur = conn.cursor()
        if postgres:
            cur.execute("""CREATE TABLE IF NOT EXISTS player_scores (
                player TEXT PRIMARY KEY, points BIGINT NOT NULL DEFAULT 0,
                last_category TEXT NOT NULL DEFAULT '', last_answer TEXT NOT NULL DEFAULT '',
                updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        else:
            cur.execute("""CREATE TABLE IF NOT EXISTS player_scores (
                player TEXT PRIMARY KEY, points INTEGER NOT NULL DEFAULT 0,
                last_category TEXT NOT NULL DEFAULT '', last_answer TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        conn.commit()
        cur.execute(_sql(postgres, "SELECT player, points FROM player_scores ORDER BY points DESC, player ASC LIMIT ?"), (limit,))
        return [{"player": row[0], "points": row[1]} for row in cur.fetchall()]
    finally:
        conn.close()


def storage_backend():
    """Describe the configured score backend without exposing credentials."""
    url = os.getenv("DATABASE_URL", "").strip()
    if url.startswith(("postgres://", "postgresql://")):
        return "postgresql"
    return "sqlite-local" if os.getenv("WGL_SQLITE_PATH", "").strip() else "unconfigured"


def check_storage():
    """Verify connectivity and that the score table can be initialized."""
    conn, postgres = _connect()
    try:
        cur = conn.cursor()
        if postgres:
            cur.execute("""CREATE TABLE IF NOT EXISTS player_scores (
                player TEXT PRIMARY KEY, points BIGINT NOT NULL DEFAULT 0,
                last_category TEXT NOT NULL DEFAULT '', last_answer TEXT NOT NULL DEFAULT '',
                updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        else:
            cur.execute("""CREATE TABLE IF NOT EXISTS player_scores (
                player TEXT PRIMARY KEY, points INTEGER NOT NULL DEFAULT 0,
                last_category TEXT NOT NULL DEFAULT '', last_answer TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        cur.execute("SELECT COUNT(*) FROM player_scores")
        cur.fetchone()
        conn.commit()
        return True
    finally:
        conn.close()
