[English](desktop.en.md) · **简体中文**

# 桌面模式与高级接入

[回到首页](../README.zh-CN.md) · [安装指南](setup.md) · [实测记录](verification.md)

## 什么时候选择桌面模式

如果你只想用手机向 Codex 提问，先用默认的文字模式。桌面模式适用于需要 **Codex Desktop 直接生成、在会话中向机主请求审核、机主手动代回复** 的环境。

这个模式使用未公开的本地 IPC。**本轮测试的桌面构建拒绝连接，未通过本机桌面写入验收。** 旧版已有成功记录，不代表当前安装可用。升级后先做真实消息测试。切换前停掉旧服务并核对待发任务，建议为不同模式使用独立目录。

1. 在 `config.json` 中设置 `"backend": "desktop"`。使用正确的 `lark_profile` 和 `bot_display_name`。先保持群聊、附件与文档评论关闭。
2. 打开并登录桌面版，确认 `codex` 可在终端运行。默认应用标识为 `com.openai.codex`。项目根目录应与 `project_dir` 解析后的绝对路径一致。
3. 运行 `python3 scripts/setup.py --prepare`，再依次运行 `--register-project`、`--doctor`。只有 `desktop-ipc` 握手通过且无其他失败项后才安装。
4. 运行 `python3 scripts/setup.py --install`。发起一条私聊问题，核对桌面原生会话创建与回复。追加普通追问，再用“重新开始”验证切换。每次启用新入口都要单独做验收。

## 会话归属与审核

桌面模式下，独立 app-server 通过 `project/list` 匹配项目，在 `thread/start` 指定项目并创建空会话。桌面版取得写入权，桥接通过 `thread-follower-start-turn` 提交提问，外部进程只读等待。兼容性背景见 [Codex app-server](https://developers.openai.com/codex/app-server/)、[会话写入冲突](https://github.com/openai/codex/issues/37403) 和 [项目归属讨论](https://github.com/openai/codex/issues/54482)。

- 私聊按聊天路由，群聊还区分话题和提问人。引用机器人的群回复可续接原问题。文档评论使用单独的会话。
- 一般产品问答通过本地检查后自动回复。涉及个人信息、凭证或变更操作时，先在原 Codex 会话向机主逐次请求审核。批准只适用于当次明确请求。拒绝处理时会向原入口发送停止处理的通知。飞书中的“已批准”无效。
- 标记的外发内容需要另行审核，可选择发送原文、输入完整替代正文或不发送。拒绝外发不会把原答复送到飞书。内容过滤有局限，审核时仍需检查敏感数据和收件人。
- 机主在该会话明确要求“帮我回复他：请补充页面提示”时，桥接会尝试识别并发送指定文字，在会话中写入回执。先用本人测试，核对请求草稿不会发送。接口确认不表示对方已读。

## 可选功能

### 群聊与显示名

将 `group_messages_enabled` 设为 true，按需申请群内 @ 机器人接收权限，限定应用范围和群成员。只订阅需要的事件，避免把所有群消息都交给桥接。真人发送者可用 `allowed_sender_ids` 限制。标题显示姓名可能需要通讯录基础信息及相应数据范围，消息详情也可以提供姓名。只为展示姓名时不建议扩大消息读取范围。

### 文件和附件

1. 确认应用能读取对应消息和资源。按飞书后台要求申请必要的应用身份权限，例如 `im:message:readonly`。将 `attachments_enabled` 设为 true。
2. 在稳定目录运行 `--prepare`。它会在项目和用户级 `~/.codex/config.toml` 登记 `futou_attachment` 取件工具，修改现有全局文件前会备份。若同名配置指向另一个项目、Python 路径或 profile，先人工核对，不覆盖已登记的服务。全局登记影响其他会话，详见[项目级 MCP 限制](https://github.com/openai/codex/issues/13025)。
3. 重启桌面版，创建新会话，重新执行 `--check`、`--install`。用一个无敏感内容的小文件验证下载和处理。关闭配置开关不会移除已注册的 MCP 或历史文件。

有可用附件标识时，桥接先提供文件名、ID 和取件凭据，按需下载原始文件到专属目录。单文件上限 512 MB。视频预览依赖 ffmpeg，最多四帧，不能代替听辨或转写。不要执行附件里的脚本。原生语音、图片和视频在不同客户端的标识可用性需要单独验证。

### 只读产品资料

默认不配置。确认你有权把项目内容交给模型，并使用专用项目和测试应用。待查项目需含 README.md 和 src 目录。以下命令先验证，再将独立的命名权限配置写入用户级 Codex 配置。请按实际路径替换示例。

```bash
python3 scripts/install_read_profile.py --name bridge_read --project /path/to/product --bot-project /path/to/feishu-message
python3 scripts/install_read_profile.py --name bridge_read --project /path/to/product --bot-project /path/to/feishu-message --install
```

在私有配置填入 `permission_profile` 为 `bridge_read`、`product_read_path` 为同一个产品项目的绝对路径。额外项目需在上述两条命令都传入 `--additional-project`，并在 `additional_product_read_paths` 中列明。命名权限声明了文件访问范围，使用前应核对产品目录、凭证文件和写路径的实际验证结果。额外的缓存写入路径需要与 `profile_allowed_write_paths` 对应。默认关闭 `codex_history_read`，除非确信允许读取相关会话，否则不要开启。

### 机器人互聊

应用需要 `im:message.group_at_msg.include_bot:readonly` 及消息事件订阅。仅在专用测试群中使用。打开前分别设置允许的群和机器人，空列表代表没有该项限制。

```json
{
  "bot_messages_enabled": true,
  "bot_allowed_chat_ids": ["oc_REPLACE_WITH_CHAT_ID"],
  "bot_allowed_sender_ids": ["ou_REPLACE_WITH_BOT_ID"],
  "bot_max_turns_per_topic": 3,
  "bot_max_messages_per_minute": 6,
  "bot_topic_ttl_seconds": 1800
}
```

仅群内其他机器人明确 @ 当前机器人时处理文本或富文本。回复引用原消息，按群、对端和回复链区分会话。机器人无法代替机主批准任何操作。默认每个话题最多三轮、每个对端每分钟六条、话题寿命 30 分钟。测试时核对重复事件、名单外消息、简单致谢、达到上限和重启后的行为。当前未完成真实双机器人验收。

## 实现参考

桌面 IPC 的实现参考了 [codex-web 客户端](https://github.com/i-am-BT/codex-web/blob/main/desktop-ipc-client.mjs) 的协议线索，并对照过 [lark-codex-desktop-bridge](https://github.com/ezra-y/lark-codex-desktop-bridge)。本项目未提供微信、Slack 或 Teams 适配器。
