"""Real PostgreSQL integration checks, enabled by CI DATABASE_URL."""
import os
import unittest
import uuid

from fastapi.testclient import TestClient

from main import app
from score_store import check_storage, get_leaderboard, record_score, storage_backend


@unittest.skipUnless(os.getenv("DATABASE_URL", "").startswith(("postgres://", "postgresql://")),
                     "PostgreSQL integration service is not configured")
class PostgreSQLIntegrationTests(unittest.TestCase):
    def test_real_postgres_persists_incremental_scores(self):
        self.assertEqual(storage_backend(), "postgresql")
        self.assertTrue(check_storage())

        player = "CI-" + uuid.uuid4().hex
        record_score(player, 11, "CI TEST", "FIRST")
        record_score(player, 7, "CI TEST", "SECOND")

        rows = get_leaderboard(100)
        matching = [row for row in rows if row["player"] == player]
        self.assertEqual(matching, [{"player": player, "points": 18}])

    def test_api_readiness_score_leaderboard_and_mvp_use_postgres(self):
        client = TestClient(app)
        player = "API-CI-" + uuid.uuid4().hex

        ready = client.get("/health/ready")
        self.assertEqual(ready.status_code, 200)
        self.assertEqual(ready.json(), {"ok": True, "database": "postgresql"})

        submitted = client.post("/api/scores", json={
            "player": player, "points": 23,
            "category": "POSTGRES API TEST", "answer": "PERSISTENCE"
        })
        self.assertEqual(submitted.status_code, 201)

        # Separate HTTP requests force independent database connections.
        board = client.get("/api/leaderboard?limit=100")
        self.assertEqual(board.status_code, 200)
        match = [row for row in board.json()["entries"] if row["player"] == player]
        self.assertEqual(match, [{"player": player, "points": 23}])

        mvp = client.get("/api/mvp")
        self.assertEqual(mvp.status_code, 200)
        self.assertEqual(mvp.json()["mvp"], {"player": player, "points": 23})


if __name__ == "__main__":
    unittest.main()
