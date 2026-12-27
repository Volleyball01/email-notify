# -*- coding: utf-8 -*-
"""
Tests for the configuration checks shared by --dry-run and real sending.
All values are made up and SMTP is mocked: nothing connects to a server.
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL_DIR))

import send_mail  # noqa: E402

SSL_CFG = {
    "SMTP_HOST": "smtp.example.com", "SMTP_PORT": "465", "SMTP_USE_TLS": "false", "SMTP_USE_SSL": "true",
    "SMTP_USER": "sender@example.com", "SMTP_PASS": "fake-pass",
    "MAIL_FROM": "sender@example.com", "MAIL_TO": "reader@example.com",
}
STARTTLS_CFG = {**SSL_CFG, "SMTP_PORT": "587", "SMTP_USE_TLS": "true", "SMTP_USE_SSL": "false"}


def without(cfg: dict, *keys: str) -> dict:
    return {k: v for k, v in cfg.items() if k not in keys}


class ConfigValidationTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cfg_path = Path(tmp.name) / "test.env"
        for name in ("SMTP", "SMTP_SSL"):
            patcher = mock.patch.object(send_mail.smtplib, name)
            setattr(self, name.lower(), patcher.start())
            self.addCleanup(patcher.stop)

    def run_main(self, cfg: dict | str, *args: str) -> str:
        text = cfg if isinstance(cfg, str) else "".join(f"{k}={v}\n" for k, v in cfg.items())
        self.cfg_path.write_text(text, encoding="utf-8")
        argv = ["send_mail.py", "--config", str(self.cfg_path), "--subject", "s", "--body", "b", *args]
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out):
            self.assertEqual(send_mail.main(), 0)
        return out.getvalue()

    def assert_rejected(self, cfg: dict | str, message: str, *args: str) -> None:
        """Dry run and real sending refuse the config with the same error, before connecting."""
        errors = []
        for mode in (["--dry-run"], []):
            with self.subTest(mode=mode or "send"):
                with self.assertRaisesRegex(ValueError, message) as caught:
                    self.run_main(cfg, *args, *mode)
                errors.append(str(caught.exception))
        self.assertEqual(len(set(errors)), 1, errors)
        self.smtp.assert_not_called()
        self.smtp_ssl.assert_not_called()

    def test_missing_smtp_settings(self) -> None:
        for key in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS"):
            self.assert_rejected(without(SSL_CFG, key), key)
            self.assert_rejected({**SSL_CFG, key: ""}, key)
        self.assert_rejected({"MAIL_FROM": "a@example.com", "MAIL_TO": "b@example.com"}, "SMTP_HOST")

    def test_unfilled_template(self) -> None:
        template = (TOOL_DIR / "mail_config.env.example").read_text(encoding="utf-8")
        self.assert_rejected(template, "placeholder")

    def test_each_placeholder(self) -> None:
        for key, value in {
            "SMTP_HOST": "<smtp-host>", "SMTP_USER": "<qq-mail-address>", "SMTP_PASS": "<gmail-app-password>",
            "MAIL_FROM": "<gmail-address>", "MAIL_TO": "real@mail.test,<recipient-2@example.com>",
        }.items():
            self.assert_rejected({**SSL_CFG, key: value}, f"{key}.*placeholder")

    def test_errors_do_not_show_the_value(self) -> None:
        for key in ("SMTP_PORT", "SMTP_USE_TLS", "SMTP_USE_SSL", "SMTP_PASS"):
            with self.assertRaises(ValueError) as caught:
                self.run_main({**SSL_CFG, key: "<misplaced-secret>"}, "--dry-run")
            self.assertNotIn("misplaced-secret", str(caught.exception))

    def test_real_addresses_in_angle_brackets_still_work(self) -> None:
        self.run_main({**SSL_CFG, "MAIL_FROM": "Me <me@mail.test>", "MAIL_TO": "<a@mail.test>, B <b@mail.test>"})
        self.smtp_ssl.assert_called_once()

    def test_overrides_replace_unfilled_addresses(self) -> None:
        cfg = {**SSL_CFG, "MAIL_FROM": "<qq-mail-address>", "MAIL_TO": "<recipient-1@example.com>"}
        self.run_main(cfg, "--dry-run", "--mail-from", "me@mail.test", "--to", "you@mail.test")

    def test_bad_port(self) -> None:
        for port in ("", "abc", "0", "-1", "65536"):
            self.assert_rejected({**SSL_CFG, "SMTP_PORT": port}, "SMTP_PORT")

    def test_misspelled_boolean(self) -> None:
        for value in ("ture", "flase", "2", "true # comment"):
            self.assert_rejected({**SSL_CFG, "SMTP_USE_SSL": value}, "SMTP_USE_SSL")
            self.assert_rejected({**STARTTLS_CFG, "SMTP_USE_TLS": value}, "SMTP_USE_TLS")

    def test_unencrypted_login_is_refused(self) -> None:
        self.assert_rejected({**SSL_CFG, "SMTP_USE_SSL": "false"}, "unencrypted")
        self.assert_rejected(without({**SSL_CFG, "SMTP_USE_TLS": "off"}, "SMTP_USE_SSL"), "unencrypted")

    def test_ssl_config_sends(self) -> None:
        # SSL wins when both are on, as before.
        for cfg in (SSL_CFG, {**SSL_CFG, "SMTP_USE_TLS": "true"}, without(SSL_CFG, "SMTP_USE_TLS"),
                    {**SSL_CFG, "SMTP_USE_TLS": ""}, {**SSL_CFG, "SMTP_USE_SSL": " YES "}):
            self.smtp_ssl.reset_mock()
            self.run_main(cfg)
            self.assertEqual(self.smtp_ssl.call_args.args, ("smtp.example.com", 465))
            server = self.smtp_ssl.return_value.__enter__.return_value
            server.login.assert_called_once_with("sender@example.com", "fake-pass")
            server.send_message.assert_called_once()
        self.smtp.assert_not_called()

    def test_starttls_config_encrypts_before_login(self) -> None:
        # Also the default when port and both switches are left out or the switches are blank.
        for cfg in (STARTTLS_CFG, without(STARTTLS_CFG, "SMTP_PORT", "SMTP_USE_TLS", "SMTP_USE_SSL"),
                    {**STARTTLS_CFG, "SMTP_USE_TLS": "", "SMTP_USE_SSL": ""}):
            self.smtp.reset_mock()
            self.run_main(cfg)
            self.assertEqual(self.smtp.call_args.args, ("smtp.example.com", 587))
            names = [c[0] for c in self.smtp.return_value.__enter__.return_value.method_calls]
            self.assertEqual(names, ["ehlo", "starttls", "ehlo", "login", "send_message"])
        self.smtp_ssl.assert_not_called()

    def test_dry_run_never_connects_and_says_so(self) -> None:
        for cfg in (SSL_CFG, STARTTLS_CFG):
            out = self.run_main(cfg, "--dry-run")
            self.assertIn("[DRY RUN] Config loaded successfully.", out)
            self.assertIn("not tested", out)
            for private in ("smtp.example.com", "sender@example.com", "reader@example.com", "fake-pass"):
                self.assertNotIn(private, out)
        self.smtp.assert_not_called()
        self.smtp_ssl.assert_not_called()


if __name__ == "__main__":
    unittest.main()
