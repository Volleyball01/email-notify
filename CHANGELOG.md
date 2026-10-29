# Changelog

## 2026-10-29

### Added

- 新增 `--theme daily-brief`：Daily-Brief 早间简报专属的杂志式 HTML 版式（`daily_brief_theme.py`），单栏表格、内联样式、手机与深色模式适配。
- 新增 `--html-out`：只渲染本地 HTML 预览，不读取配置、不发送。
- 新增渲染回归测试 `test/test_daily_brief_theme.py` 与 `test/daily-brief-fixtures/`。

### Unchanged

- 不传 `--theme` 时的通用版式、纯文本邮件、`text/plain` + `text/html` 双版本结构保持不变。

## 2026-06-01

### Added

- Added local config notes workflow.
- Documented QQ Mail SMTP setup as domestic notification option.

### Changed

- Strengthened `.gitignore` for env/config secret files.

## 2026-05-31

### Added

- 支持 Markdown 邮件发送。
- 新增 `--markdown` 参数，用于将 `--body-file` 读取的 Markdown 正文渲染为 HTML 邮件。
- Markdown 模式发送 `multipart/alternative`：
  - `text/plain; charset=utf-8`：原始 Markdown 文本
  - `text/html; charset=utf-8`：渲染后的 HTML 正文
- 新增 Markdown 邮件示例模板。

### Changed

- `dry-run` 输出改为只报告配置存在性和发送摘要，不泄露 SMTP、邮箱、密码、私人路径等配置值。
- 文档示例统一改为占位符，避免公开真实私人信息。

### Follow-up

- 观察 QQ 邮箱是否仍标记风险。
- 观察发信频率、链接数量、SMTP 来源信誉对送达和风控的影响。
- 评估是否需要固定邮件模板。
