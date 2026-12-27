#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
send_mail.py - Lightweight SMTP email sender for scripts, scheduled jobs and AI agents.

Usage:
  python send_mail.py --subject "Test" --body "Hello"
  python send_mail.py --subject "Report" --body "See attachment" --attach "D:/path/file.md"
  python send_mail.py --dry-run --subject "Test" --body "Hello"
  python send_mail.py --subject "Report" --body-file "./daily-brief.md"
  python send_mail.py --subject "Report" --body-file "./daily-brief.md" --markdown
  python send_mail.py --subject "Report" --body-file "./daily-brief.md" --markdown --html-out preview.html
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


def config_bool(cfg: Dict[str, str], key: str, default: bool) -> bool:
    """A missing or blank value means the default; a misspelled one is an error."""
    value = cfg.get(key, "").strip().lower()
    if not value:
        return default
    if value in {"1", "true", "yes", "y", "on"}:
        return True
    if value in {"0", "false", "no", "n", "off"}:
        return False
    raise ValueError(f"{key} must be true or false in mail_config.env (no comment on the same line)")


def reject_placeholder(name: str, value: str) -> None:
    """Refuse values left over from the template, such as <qq-mail-auth-code>.
    <me@my-domain> is a valid address and passes; <...@example.com> does not."""
    for item in value.split(","):
        match = re.fullmatch(r"<([^<>]*)>", item.strip())
        if match and ("@" not in match[1] or match[1].lower().endswith("@example.com")):
            raise ValueError(f"{name} still contains a template placeholder; "
                             "replace it, including the angle brackets")


def smtp_settings(cfg: Dict[str, str]) -> tuple:
    """(host, port, user, password, use_ssl), checked. Used by --dry-run and by
    send_message, so both accept the same configs. Never connects; error
    messages name the setting but never show its value."""
    for key in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS"):
        if not cfg.get(key):
            raise ValueError(f"{key} is required in mail_config.env")
        reject_placeholder(key, cfg[key])

    try:
        port = int(cfg.get("SMTP_PORT", "587"))
    except ValueError:
        port = 0
    if not 1 <= port <= 65535:
        raise ValueError("SMTP_PORT must be a number from 1 to 65535 in mail_config.env")

    use_tls = config_bool(cfg, "SMTP_USE_TLS", True)
    use_ssl = config_bool(cfg, "SMTP_USE_SSL", False)
    if not (use_tls or use_ssl):
        raise ValueError("SMTP_USE_TLS and SMTP_USE_SSL are both off: refusing an unencrypted login. "
                         "Turn on SMTP_USE_SSL (usually port 465) or SMTP_USE_TLS (usually port 587)")
    return cfg["SMTP_HOST"], port, cfg["SMTP_USER"], cfg["SMTP_PASS"], use_ssl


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


def render_markdown_html(markdown_text: str) -> str:
    """The general HTML layout for --markdown. A caller with its own layout
    renders the HTML itself and sends it with --html-file."""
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
    """True when an attribute value or CSS url() is exactly cid:<cid>
    (src="cid:x", url(cid:x)); a longer id that starts with it does not count."""
    pattern = rf"""(?:=\s*["']?|url\(\s*["']?)cid:{re.escape(cid)}(?=["')\s>]|$)"""
    return re.search(pattern, html_body) is not None


def load_inline_images(html_body: str, specs: List[str]) -> List[tuple]:
    """(cid, data, subtype) for every --inline-image the HTML references; files
    are checked here, before any SMTP connection."""
    images = []
    seen = set()
    for spec in specs:
        cid, path = parse_inline_image(spec)
        if cid in seen:
            raise ValueError(f"--inline-image {cid} is given more than once")
        seen.add(cid)
        if not html_references_cid(html_body, cid):
            print(f"[WARN] inline image {cid} is not referenced by the HTML; not attached.", file=sys.stderr)
            continue
        if not path.is_file():
            raise FileNotFoundError(f"Inline image not found: {path}")
        subtype = IMAGE_SUBTYPES.get(path.suffix.lower())  # judged by the file extension only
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
    reject_placeholder("MAIL_FROM", mail_from)
    reject_placeholder("MAIL_TO", mail_to)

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
    host, port, user, password, use_ssl = smtp_settings(cfg)

    if use_ssl:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(host, port, context=context, timeout=30) as server:
            server.login(user, password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=30) as server:
            server.ehlo()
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
    parser.add_argument("--html-out", help="Write the rendered HTML to this path and exit; no config is read and nothing is sent.")
    parser.add_argument("--attach", action="append", default=[], help="Attachment path. Can be used multiple times.")
    parser.add_argument("--mail-from", help="Override MAIL_FROM in config.")
    parser.add_argument("--to", help="Override MAIL_TO in config.")
    parser.add_argument("--dry-run", action="store_true", help="Validate config and print summary without connecting or sending.")
    args = parser.parse_args()

    if args.html_file is not None and not args.html_file.strip():
        parser.error("--html-file needs a path.")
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
        html_text = render_markdown_html(Path(args.body_file).read_text(encoding="utf-8"))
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
        html_body = render_markdown_html(body) if args.markdown else None
        inline_images = []
    msg = build_message(
        cfg, args.subject, body, args.attach, html_body=html_body, mail_from_override=args.mail_from,
        mail_to_override=args.to, inline_images=inline_images,
    )

    if args.dry_run:
        smtp_settings(cfg)
        print("[DRY RUN] Config loaded successfully.")
        print("SMTP configuration is present.")
        print("MAIL_FROM is configured.")
        print("MAIL_TO is configured.")
        print(f"SUBJECT={msg['Subject']}")
        print(f"MARKDOWN_HTML={'yes' if args.markdown else 'no'}")
        if args.html_file:
            print(f"HTML_FILE={len(html_body.encode('utf-8'))} bytes")
            print(f"INLINE_IMAGES={len(inline_images)} ({sum(len(data) for _, data, _ in inline_images)} bytes)")
        print(f"ATTACHMENTS={len(args.attach)}")
        print("SMTP login and network connection were not tested.")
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
