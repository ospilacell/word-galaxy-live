import asyncio
import json
import logging
import os
from contextlib import suppress

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent, LikeEvent, GiftEvent, FollowEvent

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("word-galaxy-live")
app = FastAPI(title="Word Galaxy LIVE Bridge")

@app.get("/")
async def health():
    return {"ok": True, "service": "Word Galaxy LIVE bridge"}

@app.websocket("/ws")
async def live_socket(ws: WebSocket):
    await ws.accept()
    client = None
    task = None
    send_lock = asyncio.Lock()

    async def send(payload):
        async with send_lock:
            await ws.send_text(json.dumps(payload, ensure_ascii=False))

    try:
        raw = await asyncio.wait_for(ws.receive_text(), timeout=25)
        data = json.loads(raw)
        if data.get("type") != "connect":
            await send({"type": "status", "message": "Kirim pesan connect dengan username."})
            await ws.close(code=1008)
            return
        username = str(data.get("username", "")).strip().lstrip("@")
        if not username or len(username) > 50 or any(c.isspace() for c in username):
            await send({"type": "status", "message": "Username tidak valid."})
            await ws.close(code=1008)
            return

        client = TikTokLiveClient(unique_id=username)

        @client.on(CommentEvent)
        async def on_comment(event):
            await send({"type": "comment", "username": getattr(event, "user", None) and getattr(event.user, "unique_id", username),
                        "nickname": getattr(getattr(event, "user", None), "nickname", username),
                        "comment": getattr(event, "comment", "")})

        @client.on(LikeEvent)
        async def on_like(event):
            await send({"type": "like", "nickname": getattr(getattr(event, "user", None), "nickname", username)})

        @client.on(GiftEvent)
        async def on_gift(event):
            gift = getattr(getattr(event, "gift", None), "name", "Gift")
            await send({"type": "gift", "nickname": getattr(getattr(event, "user", None), "nickname", username),
                        "gift": gift})

        @client.on(FollowEvent)
        async def on_follow(event):
            await send({"type": "follow", "nickname": getattr(getattr(event, "user", None), "nickname", username)})

        task = asyncio.create_task(client.start())
        await send({"type": "status", "message": "Menghubungkan ke LIVE @" + username})
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    except asyncio.TimeoutError:
        with suppress(Exception):
            await send({"type": "status", "message": "Tidak menerima konfigurasi koneksi."})
    except Exception as exc:
        log.exception("TikTok bridge session failed")
        with suppress(Exception):
            await send({"type": "status", "message": "Koneksi LIVE gagal: " + str(exc)[:180]})
    finally:
        if client is not None:
            with suppress(Exception):
                await client.stop()
        if task is not None and not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError, Exception):
                await task
