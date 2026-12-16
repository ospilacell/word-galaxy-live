"""Word Galaxy LIVE web app, score API, and TikTok LIVE WebSocket bridge."""
from pathlib import Path
import logging

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from bridge import app as bridge_app
from score_store import check_storage, get_leaderboard, record_score, storage_backend

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="Word Galaxy LIVE")
log = logging.getLogger("word-galaxy-live")


class ScoreEvent(BaseModel):
    player: str = Field(min_length=1, max_length=40)
    points: int = Field(ge=1, le=44)
    category: str = Field(default="", max_length=80)
    answer: str = Field(default="", max_length=80)


@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(BASE_DIR / "index.html", media_type="text/html")


@app.get("/health")
async def health():
    return {"ok": True, "service": "Word Galaxy LIVE"}


@app.get("/health/ready")
async def readiness():
    try:
        check_storage()
        return {"ok": True, "database": storage_backend()}
    except Exception:
        log.exception("Readiness check failed: score storage unavailable")
        raise HTTPException(status_code=503, detail="Score storage unavailable")


@app.post("/api/scores", status_code=201)
async def submit_score(event: ScoreEvent):
    player = " ".join(event.player.split()).strip()
    if not player:
        raise HTTPException(status_code=422, detail="Player name is required")
    try:
        record_score(player, event.points, event.category, event.answer)
    except Exception:
        log.exception("Score submission failed: score storage unavailable")
        raise HTTPException(status_code=503, detail="Score storage unavailable")
    return {"ok": True, "player": player, "points_added": event.points}


@app.get("/api/mvp")
async def global_mvp():
    """Return the current all-time MVP from the persistent global leaderboard."""
    try:
        entries = get_leaderboard(1)
        return {"ok": True, "mvp": entries[0] if entries else None}
    except Exception:
        log.exception("Global MVP query failed: score storage unavailable")
        raise HTTPException(status_code=503, detail="Score storage unavailable")


@app.get("/api/leaderboard")
async def leaderboard(limit: int = 20):
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=422, detail="Limit must be between 1 and 100")
    try:
        return {"ok": True, "entries": get_leaderboard(limit)}
    except Exception:
        log.exception("Leaderboard query failed: score storage unavailable")
        raise HTTPException(status_code=503, detail="Score storage unavailable")


# The bridge is deliberately namespaced so the game page owns the root URL.
app.mount("/bridge", bridge_app)
