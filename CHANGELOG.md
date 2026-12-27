**English** · [简体中文](#简体中文) · [Home](README.md)

# Change log

## 0.4.1 · 2026-12-28

- English is now the default README. The Chinese homepage and the old English link remain available. Added English setup, troubleshooting, verification notes and a translated replay.
- Renamed the repository to `bearea/feishu-codex-bridge`. Both READMEs, the plugin source and the setup assistant use `main` by default.
- Preserved the plugin ID, marketplace name and existing installation directory. See [how to update your Git remote](docs/setup.en.md#upgrade-and-uninstall).

## 0.4.0 preview

- New installations default to the local Codex app-server. Existing configurations retain their desktop behavior and plugin identity.
- Added profile selection, repeatable project registration and a redacted diagnostic report. Attachment tools stay off by default for new installations.
- Added `/ping`, `/help`, `/new`, Chinese reset commands and sender restrictions. Improved handling of consecutive messages and delivery retries.
- Document comments can use just the comment text. The official Feishu CLI now supports the event. Removed the temporary build script and preserved the previous document body behavior for legacy desktop configurations.
- Added a redacted GIF, video and setup guide.

Check the [upgrade instructions](docs/setup.en.md#upgrade-and-uninstall) and [test coverage](docs/verification.en.md) before upgrading. Verify the plugin and the stable service checkout separately.

## 简体中文

[English](#change-log) · [中文首页](README.zh-CN.md)

### 0.4.1 · 2026-12-28

- 英文首页优先，保留简体中文入口和旧英文链接。新增英文安装、排障、实测记录及翻译演示。
- GitHub 仓库改名为 `bearea/feishu-codex-bridge`。中英文首页、插件来源和安装向导统一使用默认分支 `main`。
- 保留插件 ID、插件市场名称与原安装目录。旧用户可按[升级说明](docs/setup.md#升级与卸载)更新 Git 远程地址。

### 0.4.0 预览版

- 飞书接入 Codex 的新安装默认使用本机 app-server。保留桌面 IPC 模式和现有插件标识，旧配置不会自动切换。
- 新增指定 profile 的准备命令、幂等项目登记和可脱敏分享的诊断报告。默认安装不登记全局附件服务。
- 私聊支持 `/ping`、`/help`、`/new`、中文重置和发送者名单。改进连续消息读取及消息重试恢复。
- 文档评论可以只读评论文字。新版本使用飞书官方 CLI 的事件支持，移除临时编译脚本。桌面模式的旧配置默认保留原正文读取行为。
- 更新中英文首页，加入实测 GIF、视频和安装排障指南。

升级前请阅读[迁移说明](docs/setup.md#升级与卸载)与[验证范围](docs/verification.md)。插件版本和稳定目录的服务版本应分别确认。
