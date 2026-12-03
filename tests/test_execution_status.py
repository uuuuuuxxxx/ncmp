import unittest
from unittest.mock import MagicMock, patch

import main as entry
from src.core.signer import Signer
from src.core.tasks.extra import ExtraTask


class ExecutionStatusTest(unittest.TestCase):
    def setUp(self):
        self.config = patch.object(entry, "Config").start()
        self.logger = patch.object(entry, "Logger").start()
        self.notifier = patch.object(entry, "NotificationService").start()
        self.validator = patch.object(entry, "CookieValidator").start()
        self.bot = patch.object(entry, "MusicPartnerBot").start()
        self.session = patch.object(entry.requests, "Session").start()
        self.addCleanup(patch.stopall)
        self.validator.return_value.validate.return_value = (True, "valid")

    def test_dry_run_checks_credentials_without_scoring(self):
        self.assertEqual(entry.main(dry_run=True), 0)
        self.validator.return_value.validate.assert_called_once()
        self.bot.assert_not_called()

    def test_invalid_cookie_fails_without_scoring(self):
        self.validator.return_value.validate.return_value = (False, "expired")
        self.assertEqual(entry.main(), 1)
        self.bot.assert_not_called()

    def test_failed_bot_returns_failure(self):
        self.bot.return_value.run.return_value = False
        self.assertEqual(entry.main(), 1)

    def test_successful_bot_returns_success(self):
        self.bot.return_value.run.return_value = True
        self.assertEqual(entry.main(), 0)

    def test_config_error_returns_failure(self):
        self.config.side_effect = RuntimeError("missing configuration")
        self.assertEqual(entry.main(), 1)


class ScoringConfirmationTest(unittest.TestCase):
    def test_http_200_without_evaluation_is_failure(self):
        session = MagicMock()
        session.cookies = {"__csrf": "test"}
        session.post.return_value.json.return_value = {
            "code": 200, "data": {"evaluateRes": False}
        }
        config = MagicMock()
        config.get.return_value = 3
        config.get_wait_time.return_value = 0
        signer = Signer(session, "test", MagicMock(), config)
        with self.assertRaises(RuntimeError):
            signer.sign({"id": 1, "name": "test", "authorName": "test"})

    def test_partial_extra_tasks_cannot_mark_day_successful(self):
        config = MagicMock()
        config.get.return_value = False
        extra = ExtraTask(MagicMock(), MagicMock(), config)
        extra._get_extra_tasks = MagicMock(return_value=([], 2))
        with self.assertRaises(RuntimeError):
            extra.process_extra_tasks("test")


if __name__ == "__main__":
    unittest.main()
