---
name: feishu-codex-setup
description: Set up, verify, diagnose, upgrade or uninstall Feishu Codex Bridge on macOS. Supports local app-server Q&A and opt-in Desktop IPC.
---

# 飞书接入 Codex · Feishu Codex Bridge

目标是完成可验收的链路：飞书私聊提问 → 本机 Codex 项目出现会话和提问 → Codex 生成答案 → 飞书收到答复。可选的云文档评论通道只处理明确 @ 机器人的评论，并在对应评论中答复。安装不等于验收；最后必须使用安装者自己的飞书账号发送真实问题，并核对两端。

本 Skill 随插件分发，但插件缓存目录可能在更新时改变。首次安装时把公开仓库克隆到稳定的本机目录（新安装默认 `~/Library/Application Support/FeishuCodexBridge`，已有 `~/Library/Application Support/FeishuCodexDesktopBridge` 或其他工作目录时优先核对并沿用），并只从稳定目录执行 `scripts/setup.py`、读取 `README.zh-CN.md`、安装 LaunchAgent。不要把常驻服务指向插件缓存目录。始终使用中文沟通。

## 先识别当前状态

确认 macOS、Codex Desktop 已安装并登录、`codex`、Python 3.11+、Node/npm 可用。缺少 Python 或 Node 时，优先用已安装的 Homebrew 补齐；若系统需要管理员密码或安装器确认，让用户完成该系统步骤。检查现有 `config.json`、飞书 CLI profile、Codex 项目和 LaunchAgent。若已有运行中的桥接，沿用它并补齐缺失步骤；不得覆盖已有飞书应用配置或另建同名服务。

读取 README.zh-CN.md、docs/setup.md 和 docs/verification.md。旧版没有 README.zh-CN.md 时读取原 README.md。新安装默认 app-server 文字问答。缺少 backend 的旧配置保留 desktop，先读 docs/desktop.md，不擅自迁移模式。项目配置、日志与 `.state/` 含私有数据，保持在本机且不提交仓库。App Secret 仅交给飞书 CLI 的安全存储，勿放入聊天、命令行参数、项目配置或日志。

## 引导安装

1. 若没有可沿用的桥接仓库，将 `https://github.com/bearea/feishu-codex-bridge.git` 克隆到上述稳定目录。使用默认分支 main，核对稳定目录的 plugin.json 版本与当前向导一致。不要因仓库改名移动已有目录或新建第二套服务。若目录已存在，先确认它属于该项目；保留本地私有配置和运行状态，不执行覆盖或清理。若缺少飞书 CLI，使用官方安装方法 `npm install -g @larksuite/cli`，确认 `lark-cli` 可用。机器人只需要应用身份；不要为此请求额外的用户 OAuth 权限。
2. 若用户要新建机器人，使用不会覆盖现有配置的**新 profile 名**运行 `lark-cli config init --new --name <profile>`。在后台运行并读取其验证链接；原样展示链接，并用 `lark-cli auth qrcode <原样链接> --output <相对路径>` 生成二维码给用户。使用者完成扫码登录、企业选择和必须由本人确认的步骤。等命令完成后，以 `lark-cli --profile <profile> auth status --json --verify` 核对 App ID 与 bot 身份。若用户已有应用，用 `lark-cli config init --name <profile>` 的现有应用流程，不新建应用。
3. 使用可用的浏览器自动化进入该 App ID 的飞书开发者后台，打开机器人能力，设置长连接接收事件并订阅 `im.message.receive_v1`，申请私聊接收 `im:message.p2p_msg:readonly` 和以机器人身份发送 `im:message:send_as_bot`。首次可用范围仅安装者本人。群聊、附件与通讯录等额外能力需按桌面模式指南单独选择，不在文字模式启用。每次页面变化后读取实际状态，不凭旧截图或硬编码坐标操作。若没有浏览器自动化能力，逐项给出可直接打开的后台页面并继续完成其余自动步骤。
4. 创建版本并提交必要的企业审核；如企业要求扫码、管理员审批或选择可用范围，由用户或企业管理员完成。不能绕过审核，也不能把“已提交”说成“已发布”。审核期间记录 App ID 与版本状态，允许稍后从本步骤继续。
5. 执行 `python3 scripts/setup.py --prepare --profile <profile>`，检查私有配置并按需填写机器人名称。新安装保留 `attachments_enabled: false`，不改全局 Codex 配置。执行 `python3 scripts/setup.py --register-project` 登记或复用准确路径，遇到多个匹配时先检查项目根目录。
6. 运行 `python3 scripts/setup.py --doctor --json`。对 fail 项逐一修复，首次安装前服务和监听提示属正常现象。只有检查通过后才运行 `python3 scripts/setup.py --install`。再用 `--doctor` 确认 service、im-listener，就绪不代表已成功问答。不要共享配置、日志、聊天内容或身份标识。
7. 在安装者本人和机器人私聊中验证 `/ping`，然后用无敏感内容的产品问题、追问和 `/new` 验证生成、上下文与重置。只在有权测试的入口发送。核对飞书回信与项目历史；若握手失败不擅自绕过桌面审核，改用独立配置前说明能力差异。

## 可选：云文档评论 @ 机器人

用户要在飞书云文档评论中使用机器人时，先读 docs/setup.md 的“文档评论”章节。此通道默认关闭；不要把普通文档编辑、协作者变更或未 @ 机器人的评论当成提问。

1. 检查应用身份是否具备 `docs:document.comment:read`、`docs:document.comment:create`，且已订阅并发布 `drive.notice.comment_add_v1`；确认机器人对测试文档有访问权。权限、事件订阅和文档授权是三个独立条件，按飞书后台实际状态逐项核对。
2. 运行 `lark-cli event schema drive.notice.comment_add_v1 --json` 检查事件支持。官方 1.0.99 起包含该事件。旧版建议用 `lark-cli update` 升级，按配置检查实际 event_cli。
3. 将 `comment_events_enabled` 设为 true，默认 `comment_read_body` 为 false。只有用户明确同意把 Docx 正文交给模型时才申请 `docx:document:readonly` 并打开正文读取。使用官方 CLI 时设置 `event_cli` 为 `lark-cli`。执行 `--check`、`--install` 和 `--doctor`，核对两路监听。
4. 在机器人可访问的 Docx 中新发一条明确 @ 机器人的测试评论，核对 Codex 新会话、原始评论、最终答复和飞书评论回信。旧评论不会自动补推。只完成权限或事件配置时，不得声称评论通道已验收。

桌面模式下的本机资料读取和跨 Codex 会话读取是可选的高级配置，默认关闭。只有用户明确选择本地资料目录后才运行 `scripts/install_read_profile.py`，先只检查再安装，随后复核实际只读范围和敏感答复审核。私人项目、凭证和原文外发限制不得因安装自动化而关闭。

## 可靠性边界

飞书后台 UI 和 Codex Desktop 本地 IPC 可能变化；遇到不匹配时停止对应自动操作，读取当前页面或错误并定位。保留已完成的安装状态，避免重复创建应用、重复提交版本或启动两个监听同一应用的服务。macOS 用户会话、网络与本机桥接需要持续运行，Skill 本身不是常驻服务。

## 更新

插件缓存中的安装向导与稳定目录中的常驻桥接是两份内容。更新插件时刷新已配置的 GitHub 插件源，并核对插件版本；更新桥接时先检查稳定仓库的本地修改，再按项目约定 `git pull --rebase`，处理冲突并运行相关检查，最后重启 LaunchAgent。不能只刷新插件源就声称桥接程序已更新，也不能仅重启服务就声称已获得新代码。保留私有配置和 `.state/`。

## 卸载

若用户要求卸载整个方案，在稳定桥接目录运行 `./uninstall.command`，先停止并移除 LaunchAgent，再卸载 Codex 插件。只移除插件不会自动移除独立服务。卸载前检查当前配置路径和 LaunchAgent 归属；失败时说明残留状态，不要声称已完全卸载。默认保留本机配置、消息状态、日志、Codex 会话与飞书应用；只有用户明确要求清理这些数据时才另行处理。
