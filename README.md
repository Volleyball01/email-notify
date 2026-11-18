---
cover:
  image: 文本附件/README-cover-20260602-054902.jpg
  actualRatio: '16:9'
  pixelWidth: 2000
  pixelHeight: 1125
  displayWidth: 100
  displayHeight: 320
  positionX: 50
  positionY: 50
---
# HanaAgent Email Notify

全局邮件通知工具。所有助理共用，通过命令行调用发送 SMTP 邮件。

## 工具位置

email-notify 现位于 `<仓库目录>`（私有仓库 `Volleyball01/email-notify`）。旧路径 `<工具目录>` 是指向它的目录联接（Junction），仍可使用，现有调用不用改。删除旧路径时只删联接本身（`Remove-Item` 不加 `-Recurse`），不要递归删除，否则会删掉真实文件。

```text
<仓库目录>\
├─ notify_email.ps1          ← 统一入口（推荐）
├─ send_mail.py              ← Python 发送脚本
├─ mail_config.env           ← 真实运行配置（敏感文件，已被 .gitignore 排除）
├─ mail_config.env.notes     ← 本地配置备忘/预设（敏感文件，已被 .gitignore 排除）
├─ mail_config.env.example   ← 配置模板（占位符）
├─ README.md                 ← 本文件
├─ templates\                ← 邮件正文模板
└─ setup_tests\              ← 初始化测试脚本
```

## 使用方法

### 入口选择

- **推荐**：`notify_email.ps1`（PowerShell 原生包装，参数保留可靠；日报发送链路使用同一入口）
- **备用**：直接调用 `send_mail.py`

### 普通纯文本邮件

```powershell
notify_email.ps1 --subject "标题" --body "正文"
```

### 从文件发送纯文本

不加 `--markdown` 时，`--body-file` 读取的内容会按纯文本发送。

```powershell
notify_email.ps1 --subject "标题" --body-file "<path-to-message.txt>"
```

### Markdown 邮件发送

当正文是 Markdown 文件，并希望在 QQ 邮箱、Gmail 等客户端里显示为 HTML 时，使用 `--markdown`：

```powershell
notify_email.ps1 --subject "标题" --body-file "message.md" --markdown
```

此模式会发送 `multipart/alternative` 邮件：

- `text/plain; charset=utf-8`：原始 Markdown 文本
- `text/html; charset=utf-8`：渲染后的 HTML 正文

`--markdown` 只在配合 `--body-file` 时生效；不加 `--markdown` 时保持原来的纯文本行为。

### Daily-Brief 晨报版式

Daily-Brief 早间简报使用专属的杂志式版式（`daily_brief_theme.py`）：报头日期、天气卡片、编号要闻、「今日值得读」专题卡片和寄语收尾，单栏表格布局加内联样式，支持手机宽度和深色模式，不使用图片、网页字体或脚本。其他调用方不传 `--theme` 时仍是原来的通用版式。

```powershell
notify_email.ps1 --subject "标题" --body-file "brief.md" --markdown --theme daily-brief
```

本地预览（不读取配置、不发送）：

```powershell
python send_mail.py --subject x --body-file "brief.md" --markdown --theme daily-brief --html-out "preview.html"
```

版式渲染出错时自动退回通用版式，不阻断发送。回归测试：`python -m unittest discover -s test -p "test_*.py"`。

外观参数（Daily-Brief 由 skill 设置面板控制，经 `send-if-ready.ps1` 传入）：

- `--palette amber|teal|indigo`：配色，默认琥珀。
- 封面：默认在发送时获取当天的必应每日壁纸（`daily_brief_cover.py`），作为内嵌图片随邮件发出；`--cover-file <图片>` 改用本地 .jpg/.png；`--no-cover` 不加封面。图片取不到时照常发送，只是没有封面；dry-run 不联网。

### Dry Run

用于验证配置和参数，不发送真实邮件。

```powershell
notify_email.ps1 --dry-run --subject "测试" --body "测试"
notify_email.ps1 --dry-run --subject "Markdown 测试" --body-file "message.md" --markdown
```

`dry-run` 不应输出 SMTP 地址、邮箱、密码、私人路径、私人域名等敏感配置值。

### 临时覆盖收发件人

默认情况下，工具使用 `mail_config.env` 里的 `MAIL_FROM` 和 `MAIL_TO`。如需临时覆盖发件人或收件人，可以使用 `--mail-from` 和 `--to`：

```powershell
notify_email.ps1 --subject "标题" --body "正文" --mail-from "sender@example.com" --to "recipient@example.com"
```

不传这两个参数时，仍使用配置文件里的默认值。多个收件人同样使用英文逗号分隔：

```powershell
notify_email.ps1 --subject "标题" --body "正文" --to "recipient-1@example.com,recipient-2@example.com"
```

命令行参数可能留在终端历史或日志里；真实邮箱地址也属于隐私信息，公开示例必须使用占位符。

### 附件发送

```powershell
notify_email.ps1 --subject "附件测试" --body "请查收附件。" --attach "<path-to-file.pdf>"
```

可重复使用 `--attach` 添加多个附件：

```powershell
notify_email.ps1 --subject "资料汇总" --body "请查收附件。" --attach "<path-to-file-1.pdf>" --attach "<path-to-file-2.md>"
```

### 直接调用 Python 脚本

```powershell
python <仓库目录>\send_mail.py --subject "标题" --body "正文"
```

## 参数说明

| 参数 | 说明 |
|------|------|
| `--subject` | 邮件标题（必填） |
| `--body` | 邮件正文（与 `--body-file` 二选一） |
| `--body-file` | 从文件读取正文（与 `--body` 二选一） |
| `--markdown` | 将 `--body-file` 读取的 Markdown 渲染为 HTML 邮件 |
| `--theme` | HTML 版式：`default`（默认）或 `daily-brief` |
| `--html-out` | 只把渲染后的 HTML 写到指定路径后退出，不读取配置、不发送 |
| `--palette` | daily-brief 配色：`amber`（默认）、`teal`、`indigo` |
| `--cover-file` | daily-brief 封面改用本地图片（.jpg/.png） |
| `--no-cover` | daily-brief 不加封面 |
| `--attach` | 附件路径，可多次使用 |
| `--mail-from` | 临时覆盖 `MAIL_FROM`；不传则使用配置默认值 |
| `--to` | 临时覆盖 `MAIL_TO`；不传则使用配置默认值 |
| `--dry-run` | 仅验证配置，不发邮件 |

## Markdown 正文建议

日报、简报、总结、任务完成通知等结构化邮件，优先生成 Markdown 正文文件归档，再用 `--markdown` 发送。

推荐流程：

1. 生成 `message.md`
2. 确认文件为 UTF-8 without BOM
3. 使用 `notify_email.ps1 --subject "标题" --body-file "message.md" --markdown`
4. 必要时先运行同参数的 `--dry-run`

## 初始配置

1. 复制 `mail_config.env.example` 为 `mail_config.env`
2. 填写真实 SMTP 配置；工具默认只读取 `mail_config.env`
3. 运行 `setup_tests\test_dry_run.bat` 验证配置
4. 运行 `setup_tests\test_send_mail.bat` 测试发送

### 当前推荐：QQ 邮箱 SMTP

国内每日简报的默认发信链路，当前推荐使用 QQ 邮箱 SMTP：

- `SMTP_HOST=smtp.qq.com`
- `SMTP_PORT=465`
- `SMTP_USE_TLS=false`
- `SMTP_USE_SSL=true`
- `SMTP_PASS` 必须填写 QQ 邮箱 SMTP 授权码，不是邮箱登录密码
- 多个收件人用英文逗号分隔，例如 `MAIL_TO=<recipient-1@example.com>,<recipient-2@example.com>`

配置示例请只使用占位符，不要写入真实邮箱、授权码或私人地址：

```env
SMTP_HOST=smtp.qq.com
SMTP_PORT=465
SMTP_USE_TLS=false
SMTP_USE_SSL=true
SMTP_USER=<qq-mail-address>
SMTP_PASS=<qq-mail-auth-code>
MAIL_FROM=<qq-mail-address>
MAIL_TO=<recipient-1@example.com>,<recipient-2@example.com>
```

### Gmail 备用链路

Gmail 配置仅作为国际邮箱或备用链路。未来需要时，再把本地备忘里的 Gmail 预设手动复制到 `mail_config.env`，不要让工具自动读取其它配置文件。

## 安全规则

- `mail_config.env` 包含 SMTP 授权密码，**不得读取、打印、记录或上传**
- `mail_config.env` 是真实运行配置，不应提交到 Git
- `mail_config.env.notes` 是本地配置备忘/预设文件，也不应提交到 Git
- `mail_config.env` 和 `mail_config.env.*` 已被 `.gitignore` 排除
- 不要将 `mail_config.env` 复制到任何公开目录
- 不要在公开文档里写真实 SMTP 地址、真实邮箱密码、真实私人路径或真实项目域名
- 不要在共享日志或公开命令示例里写真实收件人、发件人或私人邮箱地址
- 对外示例统一使用 `<qq-mail-auth-code>`、`<sender@example.com>`、`<path-to-file>`、`example.com` 等占位符

## 风险提示

如果邮件仍被 QQ 邮箱标记风险提示，通常与 Markdown 渲染无直接关系，可能与发信频率、链接数量、SMTP 来源信誉、账号状态或收件端风控有关。
