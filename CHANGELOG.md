# Changelog

## 2026-10-30（终审前修复）

### Fixed

- 天气预警：「、」连接的混合表述按列表项判断，「无大雨警报、雷注意报生效中」不再被当作「无预警」隐藏，而是完整显示并高亮；「无大雨、洪水警报」这类整句否定仍隐藏。
- 「日照与环境」空气方块：配合 skill 的新写法「良 · 颗粒物估算指数 84」（颗粒物估算，不是完整 AQI），等级与色阶照常；旧格式「优 · AQI 33」按原文显示。日报里的「环境数据来源」行不在卡片里重复，页脚只列出实际有的项目，如「空气、紫外线、湿度：Open-Meteo」。

## 2026-10-30

### Added

- daily-brief 封面：发送时获取当天必应每日壁纸，作为内嵌图片（cid）随邮件发出；`--cover-file` 用本地图片，`--no-cover` 关闭；取图失败不阻断发送。
- `--palette amber|teal|indigo`，默认琥珀；暖白底色（卡片约 5000K）。
- 「日照与环境」区域：日照条（日出、日落、白昼时长）与月相、湿度、空气质量、紫外线四个小方块（色阶按 AQI / WHO 紫外线惯用配色），数据来自 skill 写入日报的对应行；页脚注明 Open-Meteo。
- 版式：报头下的新闻导航、头条样式与衬线标题、来源描边按钮、降水分时段格子、「明日预报」单独一行、只有一句「无」的预警行不显示、生效预警珊瑚红高亮。

### Unchanged

- 默认版式与其他调用方不受影响。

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
