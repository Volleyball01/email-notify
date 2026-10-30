# Changelog

## 2026-10-30（日照与环境定稿、删除旧版兼容）

### Changed

- 空气质量与紫外线方块统一结构：标题「空气质量」/「紫外线」，大字是中文等级（与色条同色系、浅色和深色模式都至少 5:1 对比度），小字是「AQI 82」/「指数 7」。HTML 不再写「预测」「白天最高」，口径留在 Markdown。101–150 级在方块里显示「敏感人群注意」。
- 缺数据不再让方块消失：12–15 小时照常显示等级和数值，灰色小字写「AQI 82 · 数据不全」；「数据不足」「今日暂无数据」「暂不可用」显示为状态，不给数值和色条；湿度、紫外线同理。三项都没有数据时合并为一张「环境数据 · 暂无」。
- 页脚只列实际用到的可点击来源名：`tenki.jp 某市 · Open-Meteo · Copernicus CAMS`；空气质量或紫外线有数据时署名 Copernicus CAMS（两者都来自 Open-Meteo 基于 CAMS 的空气质量接口），只有湿度时只署名 Open-Meteo，没有环境数据时两者都不署名。

### Removed

- 旧中国 AQI（颗粒物估算指数、「优 · AQI 33」）的显示与色阶、旧标题「今日天气 — 地点」与加粗字段名（`- **天气：**`）的解析，以及对应的测试样例。
- `notify_email.bat` 旧入口（现行入口是 `notify_email.ps1`）。

## 2026-10-30（美标 AQI 与 790px 宽度）

### Changed

- 邮件最大宽度从 640px 调到 790px，窄于 790px 时自适应；手机布局不变。
- 「日照与环境」空气方块改为美标 AQI：配合 skill 的新写法「良好 · 美标 AQI 42（白天预测最高）」，方块标题为「白天最高 AQI」，数值下注「良好 · 预测」（覆盖不足 16 小时时为「数据不全」），表明这是白天预测峰值而不是实时值，按美标六级着色；「对敏感人群不健康」在方块里简写为「敏感不健康」，手机两列不折行。页脚注明「Open-Meteo 模型预报；空气质量基于 Copernicus CAMS，美标 AQI」。旧日报的颗粒物估算写法仍按原文显示。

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
