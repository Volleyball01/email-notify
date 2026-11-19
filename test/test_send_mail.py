# -*- coding: utf-8 -*-
"""
Tests for the generic sending options --html-file and --inline-image.

Run:  python -m unittest discover -s test -p "test_*.py"   (from the repo root)
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL_DIR))

import send_mail  # noqa: E402

CFG = {"MAIL_FROM": "sender@example.com", "MAIL_TO": "reader@example.com"}
HTML = '<!doctype html><html><body><img src="cid:cover" alt=""><p>正文</p></body></html>'
JPEG = b"\xff\xd8\xff\xe0fake-jpeg"


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(TOOL_DIR / "send_mail.py"), *args],
        capture_output=True, text=True, encoding="utf-8",
    )


class InlineImageOptionTest(unittest.TestCase):
    def test_spec_splits_at_the_first_equals_sign(self) -> None:
        cid, path = send_mail.parse_inline_image("cover=C:/a=b/c.jpg")
        self.assertEqual((cid, path), ("cover", Path("C:/a=b/c.jpg")))
        for bad in ("cover", "=x.jpg", "cover="):
            with self.assertRaises(ValueError):
                send_mail.parse_inline_image(bad)

    def test_cid_must_match_exactly(self) -> None:
        self.assertTrue(send_mail.html_references_cid('<img src="cid:cover">', "cover"))
        self.assertFalse(send_mail.html_references_cid('<img src="cid:cover2">', "cover"))
        self.assertFalse(send_mail.html_references_cid('<img src="cid:cover.big">', "cover"))
        self.assertFalse(send_mail.html_references_cid('<img src="cid:cover+large">', "cover"))
        self.assertFalse(send_mail.html_references_cid("<p>正文里提到 cid:cover 这几个字</p>", "cover"), "text is no reference")
        self.assertTrue(send_mail.html_references_cid("<img src=cid:cover>", "cover"))
        self.assertTrue(send_mail.html_references_cid("background:url(cid:a.b)", "a.b"))
        self.assertTrue(send_mail.html_references_cid("background:url('cid:a.b')", "a.b"))

    def test_only_referenced_pictures_are_loaded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            jpg = Path(tmp) / "c.jpg"
            jpg.write_bytes(JPEG)
            images = send_mail.load_inline_images(HTML, [f"cover={jpg}", f"other={jpg}"])
            self.assertEqual(images, [("cover", JPEG, "jpeg")])
            # an unreferenced picture is not even opened
            self.assertEqual(send_mail.load_inline_images(HTML, [f"other={Path(tmp) / 'missing.jpg'}"]), [])

    def test_same_cid_twice_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            jpg = Path(tmp) / "c.jpg"
            jpg.write_bytes(JPEG)
            with self.assertRaises(ValueError):
                send_mail.load_inline_images(HTML, [f"cover={jpg}", f"cover={jpg}"])

    def test_referenced_picture_is_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                send_mail.load_inline_images(HTML, [f"cover={Path(tmp) / 'missing.jpg'}"])
            txt = Path(tmp) / "c.txt"
            txt.write_text("x", encoding="utf-8")
            with self.assertRaises(ValueError):
                send_mail.load_inline_images(HTML, [f"cover={txt}"])

    def test_mime_structure(self) -> None:
        msg = send_mail.build_message(CFG, "subject", "纯文本", [], html_body=HTML,
                                      inline_images=[("cover", JPEG, "jpeg")])
        self.assertEqual(msg.get_content_type(), "multipart/alternative")
        plain, related = msg.get_payload()
        self.assertEqual(plain.get_content_type(), "text/plain")
        self.assertEqual(plain.get_content().strip(), "纯文本")
        self.assertEqual(related.get_content_type(), "multipart/related")
        html_part, image = related.get_payload()
        self.assertEqual(html_part.get_content(), HTML + "\n")
        self.assertEqual(image.get_content_type(), "image/jpeg")
        self.assertEqual(image["Content-ID"], "<cover>")
        self.assertEqual(image.get_payload(decode=True), JPEG)


class HtmlFileCliTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.cfg = tmp / "test.env"
        self.cfg.write_text(
            "SMTP_HOST=smtp.example.com\nSMTP_PORT=465\nSMTP_USER=sender@example.com\nSMTP_PASS=x\n"
            "MAIL_FROM=sender@example.com\nMAIL_TO=reader@example.com\n", encoding="utf-8")
        self.html = tmp / "email.html"
        self.html.write_text(HTML, encoding="utf-8")
        self.body = tmp / "brief.md"
        self.body.write_text("# 标题\n\n正文\n", encoding="utf-8")
        self.jpg = tmp / "cover.jpg"
        self.jpg.write_bytes(JPEG)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_dry_run_reports_sizes_only(self) -> None:
        r = run_cli("--config", str(self.cfg), "--subject", "s", "--body-file", str(self.body),
                    "--html-file", str(self.html), "--inline-image", f"cover={self.jpg}", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"HTML_FILE={len(HTML.encode('utf-8'))} bytes", r.stdout)
        self.assertIn(f"INLINE_IMAGES=1 ({len(JPEG)} bytes)", r.stdout)
        self.assertNotIn("THEME=", r.stdout)
        self.assertNotIn("正文", r.stdout)

    def test_missing_referenced_picture_fails_before_sending(self) -> None:
        r = run_cli("--config", str(self.cfg), "--subject", "s", "--body-file", str(self.body),
                    "--html-file", str(self.html), "--inline-image", "cover=" + str(self.jpg.with_name("nope.jpg")))
        self.assertEqual(r.returncode, 1)
        self.assertIn("Inline image not found", r.stderr)
        self.assertNotIn("Email sent", r.stdout)

    def test_conflicting_options_are_usage_errors(self) -> None:
        r = run_cli("--subject", "s", "--body-file", str(self.body), "--html-file", str(self.html), "--markdown")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--html-file cannot be combined with --markdown", r.stderr)
        r = run_cli("--subject", "s", "--body-file", str(self.body), "--inline-image", f"cover={self.jpg}")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--inline-image requires --html-file", r.stderr)
        r = run_cli("--config", str(self.cfg), "--subject", "s", "--body-file", str(self.body), "--html-file", "", "--dry-run")
        self.assertEqual(r.returncode, 2, "an empty --html-file must not fall back to a plain mail")
        self.assertIn("--html-file needs a path", r.stderr)

    def test_markdown_uses_the_general_layout(self) -> None:
        out = Path(self._tmp.name) / "preview.html"
        r = run_cli("--subject", "s", "--body-file", str(self.body), "--markdown", "--html-out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        page = out.read_text(encoding="utf-8")
        self.assertIn('<div class="email-container">', page)
        self.assertIn("<h1>标题</h1>", page)
        r = run_cli("--config", str(self.cfg), "--subject", "s", "--body-file", str(self.body), "--markdown", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("MARKDOWN_HTML=yes", r.stdout)

    def test_daily_brief_layout_options_are_gone(self) -> None:
        # The layout lives in daily-brief-skill now (email-theme/); a caller still passing
        # the old options gets a usage error instead of a silently different email.
        for old in (["--theme", "daily-brief"], ["--palette", "amber"], ["--no-cover"], ["--cover-file", str(self.jpg)]):
            r = run_cli("--config", str(self.cfg), "--subject", "s", "--body-file", str(self.body), "--markdown", "--dry-run", *old)
            self.assertEqual(r.returncode, 2, old)
            self.assertIn("unrecognized arguments", r.stderr)


if __name__ == "__main__":
    unittest.main()
