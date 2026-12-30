"""Regression checks for the fork's read-only workflow_dispatch option."""
import unittest
from unittest.mock import patch

import main as entry


class ExecutionStatusTest(unittest.TestCase):
    def setUp(self):
        for name in ("Config", "Logger", "NotificationService", "CookieValidator", "MusicPartnerBot"):
            setattr(self, name, patch.object(entry, name).start())
        self.session = patch.object(entry.requests, "Session").start()
        self.addCleanup(patch.stopall)
        self.CookieValidator.return_value.is_logged_in.return_value = True

    def test_dry_run_checks_credentials_without_scoring(self):
        self.assertEqual(entry.main(dry_run=True), 0)
        self.CookieValidator.return_value.is_logged_in.assert_called_once()
        self.CookieValidator.return_value.check_task_access.assert_called_once()
        self.MusicPartnerBot.assert_not_called()

    def test_dry_run_invalid_cookie_fails_without_scoring(self):
        self.CookieValidator.return_value.is_logged_in.return_value = False
        self.assertEqual(entry.main(dry_run=True), 1)
        self.MusicPartnerBot.assert_not_called()

    def test_failed_bot_returns_failure(self):
        self.MusicPartnerBot.return_value.run.return_value = False
        self.assertEqual(entry.main(), 1)

    def test_successful_bot_returns_success(self):
        self.MusicPartnerBot.return_value.run.return_value = True
        self.assertEqual(entry.main(), 0)

    def test_config_error_returns_failure(self):
        self.Config.side_effect = RuntimeError("missing configuration")
        self.assertEqual(entry.main(), 1)
