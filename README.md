# 📮 email-notify

一条命令发一封邮件。给脚本、定时任务和 AI Agent 用：任务跑完了，让它自己写信告诉你。

- 纯文本、Markdown、现成的 HTML 都能发，可以带附件和内嵌图片
- 发之前能先 `--dry-run` 检查配置有没有填对，不会真的寄出去
- 只有一个 Python 文件；除了 Markdown 渲染，不需要装别的包
- 邮箱和授权码只留在你电脑上的 `mail_config.env` 里

[English](#english)

## 开始用

需要 Python 3.10 或更新的版本（在 Windows 上用 3.10、3.11、3.12 和 3.14 测试过）。要发 Markdown 邮件，再装一个包：

```powershell
python -m pip install markdown
```

1. 把 `mail_config.env.example` 复制一份，改名为 `mail_config.env`
2. 填上你的 SMTP 配置
3. 先检查，再寄一封给自己：

```powershell
.\notify_email.ps1 --dry-run --subject "测试" --body "测试"
.\notify_email.ps1 --subject "测试" --body "收到就说明配好了"
```

`notify_email.ps1` 只是把参数原样交给 `send_mail.py`。不用 PowerShell 的话，直接运行 `python send_mail.py`，参数完全一样。

### 哪些邮箱能用

能用**授权码**（有的叫应用专用密码）登录 SMTP 的邮箱都可以。`SMTP_PASS` 填的就是它，不是邮箱的登录密码。下面用 QQ 邮箱和 Gmail 举例。

**QQ 邮箱**：在邮箱设置里开启 SMTP 服务，生成授权码。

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

**Gmail**：先给 Google 账号开启两步验证，再生成[应用专用密码](https://support.google.com/accounts/answer/185833)。

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USE_TLS=false
SMTP_USE_SSL=true
SMTP_USER=<gmail-address>
SMTP_PASS=<gmail-app-password>
MAIL_FROM=<gmail-address>
MAIL_TO=<recipient-1@example.com>,<recipient-2@example.com>
```

多个收件人用英文逗号隔开。其他邮箱换成它自己的服务器和端口就行。

连接必须加密，两种选一种：

- SSL：`SMTP_USE_SSL=true`，端口一般是 465
- STARTTLS：`SMTP_USE_TLS=true`、`SMTP_USE_SSL=false`，端口一般是 587。两项都不写时默认用它

两个都关掉时会直接报错，不会明文发送授权码。这两项只认 `true` / `false`（`yes` / `no`、`on` / `off`、`1` / `0` 也行），拼错会报错；同一行后面不要写注释。

只能用 OAuth 登录的邮箱暂时不支持，比如 Outlook 个人邮箱。OAuth 要在网页上授权，还要定期更新令牌，这个工具没做这个功能。
## 怎么发

```powershell
# 纯文本
.\notify_email.ps1 --subject "标题" --body "正文"

# 正文从文件里读
.\notify_email.ps1 --subject "标题" --body-file "message.txt"

# Markdown：收件人看到排好版的 HTML，不显示 HTML 的客户端看到原文
.\notify_email.ps1 --subject "标题" --body-file "message.md" --markdown

# 附件，可以写多个 --attach
.\notify_email.ps1 --subject "资料" --body "请查收" --attach "a.pdf" --attach "b.md"

# 临时换收件人
.\notify_email.ps1 --subject "标题" --body "正文" --to "someone@example.com"
```

想先看看 Markdown 排出来什么样，可以只生成网页，不读配置也不发送：

```powershell
python send_mail.py --subject x --body-file "message.md" --markdown --html-out "preview.html"
```

### 用自己排好的 HTML

```powershell
.\notify_email.ps1 --subject "标题" --body-file "brief.md" --html-file "email.html" --inline-image "cover=cover.jpg"
```

`--body-file` 仍是纯文本版本。HTML 里用 `cid:cover` 引用图片，图片会随邮件一起寄出。

- 没被 HTML 引用的图片会跳过，并给出警告
- 图片找不到，或不是 jpg、png、gif、webp，就直接报错，不会寄出一封缺图的信
- 不能和 `--markdown`、`--html-out` 一起用

## 全部参数

| 参数 | 说明 |
|---|---|
| `--subject` | 标题，必填 |
| `--body` / `--body-file` | 正文，或从文件读取正文，二选一 |
| `--markdown` | 把 `--body-file` 的 Markdown 渲染成 HTML |
| `--html-file` | 直接用这个 HTML 文件 |
| `--inline-image` | `<cid>=<路径>`，内嵌图片，可多次使用，需要 `--html-file` |
| `--html-out` | 只把 Markdown 渲染结果写到文件，不发送 |
| `--attach` | 附件，可多次使用 |
| `--mail-from` / `--to` | 临时换发件人 / 收件人 |
| `--config` | 换一份配置文件，默认是 `mail_config.env` |
| `--dry-run` | 只检查配置和参数，不连接服务器，也不发送 |

退出码：`0` 成功，`1` 配置、文件或发送出错，`2` 参数写错。

`--dry-run` 和正式发送用同一套检查：必填项、端口、加密设置，以及模板里的 `<...>` 有没有换掉。它不登录也不联网，所以查不出授权码错误、服务器地址写错，或端口和加密方式不匹配。这些要真的寄一封给自己才知道。

## 小心这些

- `mail_config.env` 里有授权码，已经被 `.gitignore` 排除，不要上传，也不要发给别人。
- 给 AI Agent 用时，告诉它不要读取或打印这个文件。`--dry-run` 不会显示邮箱、服务器和授权码。
- 写在命令行里的邮箱地址可能留在终端历史里，常用的收件人还是放进配置文件。
- 发得太勤或链接太多，邮箱服务商可能把它当成垃圾邮件。

## 测试

完整测试包含 Markdown 渲染，要先装 `markdown`。测试只用虚构配置，不会连接邮件服务器。

```powershell
python -m pip install markdown
python -m unittest discover -s test -p "test_*.py"
```

## English

A tiny command-line SMTP sender for scripts, scheduled jobs and AI agents. It sends plain text, Markdown (rendered to HTML with a plain-text fallback) or ready-made HTML, with attachments and inline images. `--dry-run` checks the configuration without connecting or sending, so it cannot detect a wrong password or an unreachable server.

Requires Python 3.10 or newer. Copy `mail_config.env.example` to `mail_config.env`, fill in your SMTP settings, then run:

```powershell
python send_mail.py --dry-run --subject "Test" --body "Hello"
python send_mail.py --subject "Test" --body "Hello"
```

It works with any mailbox that allows SMTP login with an authorization code or app password, such as QQ Mail and Gmail. Mailboxes that require OAuth, such as personal Outlook accounts, are not supported yet.

The connection must be encrypted: set `SMTP_USE_SSL=true` (usually port 465) or `SMTP_USE_TLS=true` (STARTTLS, usually port 587). With both off, the tool refuses to log in.

Markdown mode and the full test suite need `python -m pip install markdown`.

## 许可

[MIT](LICENSE)，拿去用吧。

这是我自己在用的小工具，按自己的需要更新。有改进也欢迎提 PR，我有空会看。
