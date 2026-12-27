# Changelog

## 2026-12-27

- 整理成通用版本：重写 README，加入 MIT 许可证。

## 2026-11-19

- 删除只给一份日报用的内置版式，以及参数 `--theme`、`--palette`、`--cover-file`、`--no-cover`。需要自己的版式时，先渲染好 HTML，再用 `--html-file` 发送。

## 2026-11-18

- 新增 `--html-file` 和 `--inline-image`：发送现成的 HTML，可以内嵌图片。
- 图片在连接邮件服务器之前检查，缺图时不发送。
- `.gitignore` 排除 `mail_config.env*`，模板除外。

## 2026-10-30

- 删除旧入口 `notify_email.bat`，统一用 `notify_email.ps1`。

## 2026-10-29

- 新增 `--html-out`：只生成本地预览，不发送。

## 2026-05-31

- 新增 `--markdown`：同时发送 Markdown 原文和渲染后的 HTML。
- `--dry-run` 不再显示邮箱、服务器等配置内容。
