# Email Notify TODO

## 已完成

- [x] 支持 Markdown 邮件发送。
- [x] `--markdown` 配合 `--body-file` 时发送 `multipart/alternative` 邮件。
- [x] 保留原始 Markdown 作为 `text/plain; charset=utf-8`。
- [x] 发送渲染后的 HTML 作为 `text/html; charset=utf-8`。
- [x] 不加 `--markdown` 时保持纯文本行为。
- [x] 记录本地配置备忘/预设工作流。
- [x] 强化 env/config 敏感文件忽略规则。
- [x] 文档化 QQ 邮箱 SMTP 作为国内通知选项。

## 后续观察项

- [ ] QQ 邮箱是否仍标记风险。
- [ ] 发信频率是否触发邮箱服务商风控。
- [ ] 邮件正文链接数量是否过多。
- [ ] SMTP 来源信誉是否影响送达或风险提示。
- [ ] 是否需要固定邮件模板。
