"""Word Galaxy LIVE web app and TikTok LIVE WebSocket bridge."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from bridge import app as bridge_app

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="Word Galaxy LIVE")


@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(BASE_DIR / "index.html", media_type="text/html")


@app.get("/health")
async def health():
    return {"ok": True, "service": "Word Galaxy LIVE"}


# The bridge is deliberately namespaced so the game page owns the root URL.
app.mount("/bridge", bridge_app)
