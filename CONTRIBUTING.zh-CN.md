[English](CONTRIBUTING.md) · **简体中文** · [首页](README.zh-CN.md)

# 参与 Feishu Codex Bridge

不需要飞书凭证也能运行回归测试。若你正在使用桥接，请在另一个干净检出目录做开发，不让实验代码接管已有服务。

## 第一次贡献

- **安装反馈** 在另一台 Mac 上按[安装指南](docs/setup.md)操作。报告哪个步骤与预期不同、系统版本和脱敏的检查结果。
- **兼容性测试** 从一个失败案例开始，用虚构数据模拟 CLI 输出或 app-server 帧。可以补充断线恢复、不同语言的命令提示和旧配置迁移。
- **文档** 对照[实测范围](docs/verification.md)，补充明确版本和可复现的步骤。中英文首页的默认设置应一致。

## 运行检查

在自己的 Fork 中新建分支，使用 Python 3.11 或更新版本。自动化测试只依赖 Python 标准库，安装器测试需要 zsh。回归测试使用独立的配置和临时状态目录。

```bash
python3 -m compileall -q *.py scripts tests
python3 -m unittest discover -s tests -v
zsh -n install.command
zsh -n uninstall.command
```

PR 中写清行为变化、验证方式和未覆盖的场景。修改路由、审批或权限时至少补一个拒绝路径的测试。检查 `git diff --cached`，不要提交本机配置、日志、飞书 ID、文档 token、附件或未经脱敏的录屏。遇到可泄露数据的问题，请勿把真实内容贴进公开 Issue。

## 代码入口

| 模块 | 用途 |
| --- | --- |
| `scripts/setup.py`、`bridge_config.py` | 预检、配置、项目登记、LaunchAgent |
| `bridge.py` | 接收事件、路由、投递和桌面审核 |
| `codex_rpc.py`、`text_session.py` | app-server 通信和持久文字会话 |
| `desktop_ipc.py`、`manual_reply.py` | 原生桌面会话和机主回复识别 |
| `comment_channel.py`、`bot_channel.py` | 云文档评论与机器人互聊 |
| `privacy.py`、`attachment_store.py`、`attachment_mcp.py` | 内容检查和按需取件 |
