import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from main import app


class AppSmokeTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_home_serves_game_html(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers.get("content-type", ""))
        self.assertIn("Word Galaxy", response.text)
        self.assertIn("globalBoard", response.text)

    def test_main_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("ok"), True)

    def test_server_mode_websocket_uses_same_production_host_by_default(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
        self.assertIn('location.host+"/bridge/ws"', html)
        self.assertIn('wss://domain-produksi/bridge/ws', html)
        self.assertIn('Enzonic Server Mode', html)

    def test_persistent_node_server_entrypoint_is_configured(self):
        import json

        root = Path(__file__).resolve().parents[1]
        package = json.loads((root / "package.json").read_text(encoding="utf-8"))
        server = (root / "server.mjs").read_text(encoding="utf-8")
        self.assertEqual(package["scripts"]["start"], "node server.mjs")
        self.assertIn('process.env.PORT || 8000', server)
        self.assertIn('new WebSocketServer', server)
        self.assertIn('"/health/ready"', server)

    def test_bridge_error_status_is_preserved_after_socket_close(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
        self.assertIn("closeMessage=d.message", html)
        self.assertIn('Koneksi LIVE terputus.', html)

    def test_live_websocket_reconnect_uses_backoff_and_manual_disconnect_cancels_it(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
        self.assertIn("reconnectAttempts=Math.min(reconnectAttempts+1,6)", html)
        self.assertIn("Math.min(30000,1000*Math.pow(2,reconnectAttempts-1))", html)
        self.assertIn("reconnectWanted=false", html)
        self.assertIn("event.code!==1008", html)

    def test_tiktok_disconnect_closes_browser_socket_for_reconnect(self):
        bridge = (Path(__file__).resolve().parents[1] / "bridge.py").read_text(encoding="utf-8")
        self.assertIn('await ws.close(code=1012, reason="TikTok LIVE disconnected")', bridge)
        self.assertIn('await ws.close(code=1012, reason="TikTok LIVE connection failed")', bridge)

    def test_bridge_connection_errors_have_explicit_error_state(self):
        bridge = (Path(__file__).resolve().parents[1] / "bridge.py").read_text(encoding="utf-8")
        self.assertIn('"state": "error"', bridge)

    def test_bridge_health(self):
        response = self.client.get("/bridge/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("ok"), True)

    def test_bridge_rejects_invalid_connection_username(self):
        with self.client.websocket_connect("/bridge/ws") as websocket:
            websocket.send_text('{"type":"connect","username":"bad user"}')
            message = websocket.receive_json()
            self.assertEqual(message.get("type"), "status")
            self.assertIn("tidak valid", message.get("message", ""))

    def test_bridge_rejects_non_object_initial_json(self):
        with self.client.websocket_connect("/bridge/ws") as websocket:
            websocket.send_text("[]")
            message = websocket.receive_json()
            self.assertEqual(message.get("type"), "status")
            self.assertIn("objek JSON", message.get("message", ""))

    def test_bridge_rejects_non_connect_initial_message(self):
        with self.client.websocket_connect("/bridge/ws") as websocket:
            websocket.send_text('{"type":"ping"}')
            message = websocket.receive_json()
            self.assertEqual(message.get("type"), "status")
            self.assertIn("connect", message.get("message", ""))

    def test_bridge_reports_malformed_initial_json(self):
        with self.client.websocket_connect("/bridge/ws") as websocket:
            websocket.send_text("{not-json")
            message = websocket.receive_json()
            self.assertEqual(message.get("type"), "status")
            self.assertIn("Bridge error", message.get("message", ""))

    def test_storage_readiness(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"WGL_SQLITE_PATH": os.path.join(directory, "ready.db"), "DATABASE_URL": ""}):
                response = self.client.get("/health/ready")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"ok": True, "database": "sqlite-local"})
                board = self.client.get("/api/leaderboard")
                self.assertEqual(board.status_code, 200)
                self.assertEqual(board.json()["entries"], [])

    def test_missing_database_url_requires_explicit_local_sqlite(self):
        with patch.dict(os.environ, {"DATABASE_URL": "", "WGL_SQLITE_PATH": ""}):
            ready = self.client.get("/health/ready")
            board = self.client.get("/api/leaderboard")
            mvp = self.client.get("/api/mvp")
            score = self.client.post("/api/scores", json={
                "player": "No Database", "points": 5
            })
            self.assertEqual(ready.status_code, 503)
            self.assertEqual(board.status_code, 503)
            self.assertEqual(mvp.status_code, 503)
            self.assertEqual(score.status_code, 503)

    def test_invalid_database_url_does_not_fall_back(self):
        with patch.dict(os.environ, {"DATABASE_URL": "mysql://invalid", "WGL_SQLITE_PATH": ":memory:"}):
            response = self.client.get("/health/ready")
            self.assertEqual(response.status_code, 503)

    def test_whitespace_player_name_is_rejected(self):
        response = self.client.post("/api/scores", json={
            "player": "   ", "points": 10
        })
        self.assertEqual(response.status_code, 422)

    def test_score_submission_and_leaderboard(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"WGL_SQLITE_PATH": os.path.join(directory, "test.db"), "DATABASE_URL": ""}):
                first = self.client.post("/api/scores", json={
                    "player": "TestPlayer", "points": 12,
                    "category": "TEST CATEGORY", "answer": "TEST ANSWER"
                })
                second = self.client.post("/api/scores", json={
                    "player": "TestPlayer", "points": 8,
                    "category": "TEST CATEGORY", "answer": "ANOTHER ANSWER"
                })
                board = self.client.get("/api/leaderboard")
                self.assertEqual(first.status_code, 201)
                self.assertEqual(second.status_code, 201)
                self.assertEqual(board.status_code, 200)
                self.assertEqual(board.json()["entries"][0]["player"], "TestPlayer")
                self.assertEqual(board.json()["entries"][0]["points"], 20)

    def test_score_rejects_invalid_points(self):
        response = self.client.post("/api/scores", json={
            "player": "TestPlayer", "points": 0
        })
        self.assertEqual(response.status_code, 422)

    def test_score_rejects_points_above_game_cap(self):
        response = self.client.post("/api/scores", json={
            "player": "TestPlayer", "points": 45
        })
        self.assertEqual(response.status_code, 422)

    def test_global_mvp_is_empty_before_any_scores(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"WGL_SQLITE_PATH": os.path.join(directory, "empty-mvp.db"), "DATABASE_URL": ""}):
                response = self.client.get("/api/mvp")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"ok": True, "mvp": None})

    def test_global_mvp_returns_top_persistent_player(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"WGL_SQLITE_PATH": os.path.join(directory, "mvp.db"), "DATABASE_URL": ""}):
                self.client.post("/api/scores", json={"player": "Pilot One", "points": 12})
                self.client.post("/api/scores", json={"player": "Pilot Two", "points": 20})
                response = self.client.get("/api/mvp")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["mvp"], {"player": "Pilot Two", "points": 20})

    def test_leaderboard_limit_bounds(self):
        self.assertEqual(self.client.get("/api/leaderboard?limit=0").status_code, 422)
        self.assertEqual(self.client.get("/api/leaderboard?limit=101").status_code, 422)

    def test_player_name_is_normalized_before_scoring(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"WGL_SQLITE_PATH": os.path.join(directory, "normalized.db"), "DATABASE_URL": ""}):
                response = self.client.post("/api/scores", json={
                    "player": "  Galaxy   Pilot  ", "points": 7
                })
                board = self.client.get("/api/leaderboard")
                self.assertEqual(response.status_code, 201)
                self.assertEqual(response.json()["player"], "Galaxy Pilot")
                self.assertEqual(board.json()["entries"][0]["player"], "Galaxy Pilot")


    def test_round_mvp_uses_only_current_round_points(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
        self.assertIn("roundScores={}", html)
        self.assertIn("roundScores[name]=(roundScores[name]||0)+pts", html)
        self.assertIn("solved.hints={};combo={};roundScores={};", html)
        self.assertIn('function showResult(all){sfx("end");let arr=Object.entries(roundScores)', html)


    def test_global_leaderboard_ignores_stale_refresh_responses(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
        self.assertIn("let globalBoardRequest=0;", html)
        self.assertIn("const requestId=++globalBoardRequest;", html)
        self.assertIn("if(requestId!==globalBoardRequest)return;", html)
        self.assertIn("if(requestId===globalBoardRequest)board.textContent", html)

    def test_mvp_stays_in_sync_with_leaderboard_after_new_scores(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {
                "WGL_SQLITE_PATH": os.path.join(directory, "mvp-sync.db"),
                "DATABASE_URL": ""
            }):
                self.client.post("/api/scores", json={"player": "Pilot One", "points": 12})
                self.client.post("/api/scores", json={"player": "Pilot Two", "points": 20})
                board_before = self.client.get("/api/leaderboard").json()["entries"]
                mvp_before = self.client.get("/api/mvp").json()["mvp"]
                self.assertEqual(mvp_before, board_before[0])
                self.client.post("/api/scores", json={"player": "Pilot One", "points": 15})
                board_after = self.client.get("/api/leaderboard").json()["entries"]
                mvp_after = self.client.get("/api/mvp").json()["mvp"]
                self.assertEqual(board_after[0], {"player": "Pilot One", "points": 27})
                self.assertEqual(mvp_after, board_after[0])


    def test_bridge_connection_timeout_explains_server_mode_requirement(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")
        self.assertIn("12000", html)
        self.assertIn("Waktu koneksi habis", html)
        self.assertIn("Server Mode", html)
        self.assertIn("window.clearTimeout(connectTimer)", html)
        self.assertIn('closeMessage="Waktu koneksi habis.', html)
        self.assertIn('Koneksi LIVE terputus.', html)


if __name__ == "__main__":
    unittest.main()
