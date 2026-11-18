#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
send_mail.py - Lightweight SMTP email sender for HanaAgent / Codex / OpenCode.

Usage:
  python send_mail.py --subject "Test" --body "Hello"
  python send_mail.py --subject "Report" --body "See attachment" --attach "D:/path/file.md"
  python send_mail.py --dry-run --subject "Test" --body "Hello"
  python send_mail.py --subject "Report" --body-file "./daily-brief.md"
  python send_mail.py --subject "Report" --body-file "./daily-brief.md" --markdown
  python send_mail.py --subject "Brief" --body-file "./daily-brief.md" --markdown --theme daily-brief
  python send_mail.py --subject "Brief" --body-file "./daily-brief.md" --markdown --theme daily-brief --html-out preview.html
  python send_mail.py --subject "Brief" --body-file "./brief.md" --html-file "./email.html" --inline-image "cover=./cover.jpg"
"""

from __future__ import annotations

import argparse
import re
import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path
from typing import Dict, List


def load_env(path: Path) -> Dict[str, str]:
    env: Dict[str, str] = {}
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip('"').strip("'")
    return env


def as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


THEMES = ("default", "daily-brief")


def markdown_to_html(markdown_text: str) -> str:
    local_deps = Path(__file__).resolve().parent / "python_deps"
    if local_deps.exists() and str(local_deps) not in sys.path:
        sys.path.insert(0, str(local_deps))

    try:
        import markdown  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError("缺少 markdown 依赖，请运行：py -3 -m pip install markdown") from exc

    return markdown.markdown(
        markdown_text,
        extensions=["extra", "sane_lists", "nl2br"],
        output_format="html5",
    )


COVER_CID = "daily-brief-cover"


def _import_local(name: str):
    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    return __import__(name)


PALETTES = ("amber", "teal", "indigo")


def fetch_cover(theme: str, enabled: bool, cover_file: str | None = None):
    """The cover picture for the daily-brief layout (a local file, or today's
    Bing picture), or None (never raises)."""
    if theme != "daily-brief" or not enabled:
        return None
    try:
        module = _import_local("daily_brief_cover")
        cover = module.load_local_cover(Path(cover_file)) if cover_file else module.fetch_bing_cover()
    except Exception:
        cover = None
    if cover is None:
        print("[WARN] cover image unavailable, sending without it.", file=sys.stderr)
    return cover


def render_markdown_html(
    markdown_text: str, theme: str = "default", cover: Dict[str, str] | None = None, palette: str = "amber"
) -> str:
    if theme == "daily-brief":
        try:
            render_daily_brief = _import_local("daily_brief_theme").render_daily_brief
            return render_daily_brief(markdown_text, markdown_to_html, cover=cover, palette=palette)
        except Exception as exc:  # never block a send on layout problems
            print(f"[WARN] daily-brief theme failed, using default layout: {exc}", file=sys.stderr)

    body_html = markdown_to_html(markdown_text)
    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{
      margin: 0;
      padding: 0;
      background: #ffffff;
      color: #222222;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", Arial, sans-serif;
      font-size: 16px;
      line-height: 1.75;
    }}
    .email-container {{
      max-width: 720px;
      margin: 0 auto;
      padding: 32px 24px;
    }}
    a {{
      color: #2563eb;
      text-decoration: underline;
    }}
    p {{
      margin: 0 0 16px;
    }}
    h1, h2, h3 {{
      color: #111111;
      line-height: 1.35;
      margin-top: 0;
      margin-bottom: 16px;
      font-weight: 700;
    }}
    h4, h5, h6 {{
      color: #111111;
      line-height: 1.35;
      margin: 0 0 12px;
      font-weight: 700;
    }}
    h1 {{
      font-size: 1.7em;
    }}
    h2 {{
      font-size: 1.35em;
      border-bottom: 1px solid #e5e7eb;
      padding-bottom: 0.25em;
    }}
    h3 {{
      font-size: 1.15em;
    }}
    ul, ol {{
      padding-left: 1.5em;
      margin: 0 0 16px;
    }}
    li {{
      margin: 0.2em 0;
    }}
    blockquote {{
      margin: 1em 0;
      padding: 0.2em 1em;
      color: #555555;
      border-left: 4px solid #d1d5db;
      background: #fafafa;
    }}
    hr {{
      border: none;
      border-top: 1px solid #dddddd;
      margin: 24px 0;
    }}
    em {{
      color: #555555;
    }}
    code {{
      font-family: "JetBrains Mono", "Consolas", "Menlo", "Monaco", "Courier New", monospace;
      font-size: 0.95em;
      background: #f3f4f6;
      padding: 0.12em 0.3em;
      border-radius: 4px;
    }}
    pre {{
      overflow-x: auto;
      padding: 12px 14px;
      background: #f6f8fa;
      border-radius: 8px;
    }}
    pre code {{
      background: transparent;
      padding: 0;
      border-radius: 0;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 1em 0;
    }}
    th, td {{
      border: 1px solid #e5e7eb;
      padding: 6px 8px;
      text-align: left;
      vertical-align: top;
    }}
    th {{
      background: #f9fafb;
      font-weight: 600;
    }}
    img {{
      max-width: 100%;
      height: auto;
    }}
  </style>
</head>
<body>
  <div class="email-container">
{body_html}
  </div>
</body>
</html>"""


IMAGE_SUBTYPES = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".gif": "gif", ".webp": "webp"}


def parse_inline_image(spec: str) -> tuple:
    """'<cid>=<path>' (split at the first '=') -> (cid, Path). Raises ValueError."""
    cid, sep, path = spec.partition("=")
    cid, path = cid.strip(), path.strip()
    if not sep or not cid or not path:
        raise ValueError(f"--inline-image expects <cid>=<path>: {spec}")
    return cid, Path(path).expanduser()


def html_references_cid(html_body: str, cid: str) -> bool:
    """True when the HTML uses exactly cid:<cid> (not a longer id that starts with it)."""
    return re.search(rf"cid:{re.escape(cid)}(?![\w.@-])", html_body) is not None


def load_inline_images(html_body: str, specs: List[str]) -> List[tuple]:
    """(cid, data, subtype) for every --inline-image the HTML references; files
    are checked here, before any SMTP connection."""
    images = []
    for spec in specs:
        cid, path = parse_inline_image(spec)
        if not html_references_cid(html_body, cid):
            print(f"[WARN] inline image {cid} is not referenced by the HTML; not attached.", file=sys.stderr)
            continue
        if not path.is_file():
            raise FileNotFoundError(f"Inline image not found: {path}")
        subtype = IMAGE_SUBTYPES.get(path.suffix.lower())
        if subtype is None:
            raise ValueError(f"Inline image must be .jpg/.jpeg/.png/.gif/.webp: {path}")
        images.append((cid, path.read_bytes(), subtype))
    return images


def build_message(
    cfg: Dict[str, str],
    subject: str,
    body: str,
    attachments: List[str],
    html_body: str | None = None,
    mail_from_override: str | None = None,
    mail_to_override: str | None = None,
    inline_images: List[tuple] | None = None,
) -> EmailMessage:
    mail_from = mail_from_override or cfg.get("MAIL_FROM") or cfg.get("SMTP_USER")
    mail_to = mail_to_override or cfg.get("MAIL_TO")
    if not mail_from:
        raise ValueError("MAIL_FROM or SMTP_USER is required in mail_config.env")
    if not mail_to:
        raise ValueError("MAIL_TO is required in mail_config.env")

    msg = EmailMessage()
    msg["From"] = mail_from
    msg["To"] = mail_to
    msg["Subject"] = subject
    msg.set_content(body, subtype="plain", charset="utf-8")
    if html_body is not None:
        msg.add_alternative(html_body, subtype="html", charset="utf-8")
        # Pictures referenced as cid:<id> travel inside the HTML part (multipart/related).
        html_part = msg.get_payload()[-1]
        for cid, data, subtype in inline_images or []:
            html_part.add_related(data, maintype="image", subtype=subtype, cid=f"<{cid}>", disposition="inline")

    for item in attachments:
        file_path = Path(item).expanduser()
        if not file_path.exists():
            raise FileNotFoundError(f"Attachment not found: {file_path}")
        data = file_path.read_bytes()
        msg.add_attachment(
            data,
            maintype="application",
            subtype="octet-stream",
            filename=file_path.name,
        )
    return msg


def send_message(cfg: Dict[str, str], msg: EmailMessage) -> None:
    host = cfg.get("SMTP_HOST")
    port = int(cfg.get("SMTP_PORT", "587"))
    user = cfg.get("SMTP_USER")
    password = cfg.get("SMTP_PASS")
    use_tls = as_bool(cfg.get("SMTP_USE_TLS"), True)
    use_ssl = as_bool(cfg.get("SMTP_USE_SSL"), False)

    if not host:
        raise ValueError("SMTP_HOST is required in mail_config.env")
    if not user:
        raise ValueError("SMTP_USER is required in mail_config.env")
    if not password:
        raise ValueError("SMTP_PASS is required in mail_config.env")

    if use_ssl:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(host, port, context=context, timeout=30) as server:
            server.login(user, password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=30) as server:
            server.ehlo()
            if use_tls:
                context = ssl.create_default_context()
                server.starttls(context=context)
                server.ehlo()
            server.login(user, password)
            server.send_message(msg)


def main() -> int:
    parser = argparse.ArgumentParser(description="Send an email via SMTP.")
    parser.add_argument("--config", default="mail_config.env", help="Path to config env file.")
    parser.add_argument("--subject", required=True, help="Email subject.")
    parser.add_argument("--body", help="Email body text.")
    parser.add_argument("--body-file", help="Path to file containing email body.")
    parser.add_argument("--markdown", action="store_true", help="Render --body-file Markdown as HTML email.")
    parser.add_argument("--html-file", help="Use this ready-made HTML file as the HTML part; --body/--body-file stays the plain-text part. Not with --markdown.")
    parser.add_argument("--inline-image", action="append", default=[], metavar="CID=PATH",
                        help="Embed a picture the HTML references as cid:<CID>. Needs --html-file. Can be used multiple times.")
    parser.add_argument("--theme", choices=THEMES, default="default", help="HTML layout for --markdown (default: default).")
    parser.add_argument("--html-out", help="Write the rendered HTML to this path and exit; no config is read and nothing is sent.")
    parser.add_argument("--no-cover", action="store_true", help="daily-brief layout without the daily cover picture.")
    parser.add_argument("--cover-file", help="daily-brief cover from a local .jpg/.png instead of today's Bing picture.")
    parser.add_argument("--palette", choices=PALETTES, default="amber", help="daily-brief colour palette (default: amber).")
    parser.add_argument("--attach", action="append", default=[], help="Attachment path. Can be used multiple times.")
    parser.add_argument("--mail-from", help="Override MAIL_FROM in config.")
    parser.add_argument("--to", help="Override MAIL_TO in config.")
    parser.add_argument("--dry-run", action="store_true", help="Validate config and print summary without sending.")
    args = parser.parse_args()

    if args.html_file and args.markdown:
        parser.error("--html-file cannot be combined with --markdown.")
    if args.inline_image and not args.html_file:
        parser.error("--inline-image requires --html-file.")
    if args.html_file and args.html_out:
        parser.error("--html-out cannot be combined with --html-file.")

    if args.html_out:
        if not (args.markdown and args.body_file):
            parser.error("--html-out requires --markdown and --body-file.")
        out_path = Path(args.html_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        cover = fetch_cover(args.theme, not args.no_cover, args.cover_file)
        cover_info = None
        if cover is not None:
            # The preview references the picture as a file next to the HTML.
            cover_file = out_path.with_name(f"{out_path.stem}-cover.{'jpg' if cover.subtype == 'jpeg' else cover.subtype}")
            cover_file.write_bytes(cover.data)
            cover_info = {"src": cover_file.name, "title": cover.title, "credit": cover.credit}
        html_text = render_markdown_html(Path(args.body_file).read_text(encoding="utf-8"), args.theme, cover_info, args.palette)
        out_path.write_text(html_text, encoding="utf-8")
        print(f"HTML preview written: {out_path} ({len(html_text.encode('utf-8'))} bytes)")
        return 0

    script_dir = Path(__file__).resolve().parent
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = script_dir / config_path

    cfg = load_env(config_path)

    if args.body_file:
        body = Path(args.body_file).read_text(encoding="utf-8")
    elif args.body:
        if args.markdown:
            parser.error("--markdown requires --body-file.")
        body = args.body
    else:
        parser.error("Either --body or --body-file is required.")

    if args.html_file:
        # Ready-made HTML: no Markdown conversion and no built-in layout.
        html_body = Path(args.html_file).read_text(encoding="utf-8")
        inline_images = load_inline_images(html_body, args.inline_image)
    else:
        # The cover is fetched only for a real send; a dry run stays offline.
        cover = fetch_cover(args.theme, args.markdown and not args.no_cover and not args.dry_run, args.cover_file)
        cover_info = {"src": f"cid:{COVER_CID}", "title": cover.title, "credit": cover.credit} if cover else None
        html_body = render_markdown_html(body, args.theme, cover_info, args.palette) if args.markdown else None
        inline_images = [(COVER_CID, cover.data, cover.subtype)] if cover and html_body and f"cid:{COVER_CID}" in html_body else []
    msg = build_message(
        cfg, args.subject, body, args.attach, html_body=html_body, mail_from_override=args.mail_from,
        mail_to_override=args.to, inline_images=inline_images,
    )

    if args.dry_run:
        print("[DRY RUN] Config loaded successfully.")
        print("SMTP configuration is present.")
        print("MAIL_FROM is configured.")
        print("MAIL_TO is configured.")
        print(f"SUBJECT={msg['Subject']}")
        print(f"MARKDOWN_HTML={'yes' if args.markdown else 'no'}")
        if args.html_file:
            print(f"HTML_FILE={len(html_body.encode('utf-8'))} bytes")
            print(f"INLINE_IMAGES={len(inline_images)} ({sum(len(data) for _, data, _ in inline_images)} bytes)")
        else:
            print(f"THEME={args.theme}")
            print(f"PALETTE={args.palette}")
        print(f"ATTACHMENTS={len(args.attach)}")
        return 0

    send_message(cfg, msg)
    print("Email sent successfully.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        raise SystemExit(1)
