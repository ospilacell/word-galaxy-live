"""Real PostgreSQL integration checks, enabled by CI DATABASE_URL."""
import os
import unittest
import uuid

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


if __name__ == "__main__":
    unittest.main()
