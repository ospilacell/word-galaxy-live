"""Enzonic entrypoint for Word Galaxy LIVE.

The TikTok LIVE WebSocket bridge is implemented in bridge.py.
Mount it as an ASGI sub-application so HTTP and WebSocket routes remain available.
"""
from fastapi import FastAPI
from bridge import app as bridge_app

app = FastAPI(title="Word Galaxy LIVE")
app.mount("/", bridge_app)
