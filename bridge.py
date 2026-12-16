"""Word Galaxy LIVE — bridge komunitas eksperimental untuk event TikTok LIVE.
Jalankan sebagai layanan Python terpisah; bukan API resmi TikTok.
Jangan pernah meminta atau menyimpan password, OTP, cookie, maupun token akun.
"""
import asyncio
import json
import logging
from contextlib import suppress

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from TikTokLive import TikTokLiveClient
from TikTokLive.events import ConnectEvent, DisconnectEvent, CommentEvent, LikeEvent, GiftEvent, FollowEvent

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
    client_task = None
    send_lock = asyncio.Lock()

    async def send(payload):
        async with send_lock:
            await ws.send_text(json.dumps(payload, ensure_ascii=False))

    try:
        raw = await asyncio.wait_for(ws.receive_text(), timeout=30)
        config = json.loads(raw)
        if not isinstance(config, dict):
            await send({"type": "status", "message": "Konfigurasi koneksi harus berupa objek JSON."})
            await ws.close(code=1008)
            return
        if config.get("type") != "connect":
            await send({"type": "status", "message": "Pesan awal harus bertipe connect."})
            await ws.close(code=1008)
            return

        username = str(config.get("username", "")).strip().lstrip("@")
        if (not username or len(username) > 50 or
                any(ch.isspace() for ch in username)):
            await send({"type": "status", "message": "Username TikTok tidak valid."})
            await ws.close(code=1008)
            return

        client = TikTokLiveClient(unique_id=username)

        @client.on(ConnectEvent)
        async def on_connect(event):
            room_id = getattr(event, "room_id", None) or getattr(client, "room_id", None)
            await send({
                "type": "status",
                "state": "connected",
                "message": "Terhubung ke LIVE @" + username,
                "room_id": str(room_id) if room_id else None,
            })

        @client.on(DisconnectEvent)
        async def on_disconnect(event):
            await send({
                "type": "status",
                "state": "disconnected",
                "message": "Koneksi LIVE terputus.",
            })
            with suppress(Exception):
                await ws.close(code=1012, reason="TikTok LIVE disconnected")

        @client.on(CommentEvent)
        async def on_comment(event):
            user = getattr(event, "user", None)
            await send({
                "type": "comment",
                "username": getattr(user, "unique_id", username),
                "nickname": getattr(user, "nickname", username),
                "comment": getattr(event, "comment", ""),
            })

        @client.on(LikeEvent)
        async def on_like(event):
            user = getattr(event, "user", None)
            await send({"type": "like", "nickname": getattr(user, "nickname", username), "count": getattr(event, "count", 1)})

        @client.on(GiftEvent)
        async def on_gift(event):
            user = getattr(event, "user", None)
            gift = getattr(event, "gift", None)
            await send({
                "type": "gift",
                "nickname": getattr(user, "nickname", username),
                "gift": getattr(gift, "name", "Gift"),
                "count": int(getattr(event, "repeat_count", 1) or 1),
                "diamond_count": int(getattr(gift, "diamond_count", 0) or 0),
            })

        @client.on(FollowEvent)
        async def on_follow(event):
            user = getattr(event, "user", None)
            await send({"type": "follow", "nickname": getattr(user, "nickname", username)})

        async def run_client():
            try:
                await send({"type": "status", "state": "connecting", "message": "Menghubungkan ke LIVE @" + username})
                await client.start()
            except Exception as exc:
                log.exception("TikTok LIVE connection failed")
                with suppress(Exception):
                    await send({"type": "status", "state": "error", "message": "Koneksi LIVE gagal: " + str(exc)[:160]})
                with suppress(Exception):
                    await ws.close(code=1012, reason="TikTok LIVE connection failed")

        client_task = asyncio.create_task(run_client())
        while not client_task.done():
            # Pantau koneksi browser dan tugas TikTok secara bersamaan.
            receive_task = asyncio.create_task(ws.receive_text())
            done, pending = await asyncio.wait(
                {receive_task, client_task},
                return_when=asyncio.FIRST_COMPLETED,
            )
            if receive_task in done:
                # Propagate WebSocketDisconnect into the cleanup handler.
                await receive_task
            if client_task in done:
                # Do not leave a pending receive coroutine attached to a
                # socket whose TikTok client has already stopped.
                if receive_task in pending:
                    receive_task.cancel()
                    with suppress(asyncio.CancelledError, Exception):
                        await receive_task
                break

    except WebSocketDisconnect:
        pass
    except asyncio.TimeoutError:
        with suppress(Exception):
            await send({"type": "status", "message": "Konfigurasi koneksi tidak diterima."})
    except Exception as exc:
        log.exception("Bridge session error")
        with suppress(Exception):
            await send({"type": "status", "message": "Bridge error: " + str(exc)[:160]})
    finally:
        if client is not None:
            with suppress(Exception):
                await client.disconnect()
        if client_task is not None and not client_task.done():
            client_task.cancel()
            with suppress(asyncio.CancelledError, Exception):
                await client_task
