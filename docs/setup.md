[English](setup.en.md) · **简体中文**

# 安装、迁移与排障

[首页](../README.zh-CN.md) · [配置样例](../config.example.json) · [桌面模式](desktop.md) · [验证记录](verification.md)

## 先选运行方式

新安装先用 `app-server`。已有配置没有 `backend` 时继续使用 `desktop`。两个模式分别由本机 app-server 和 Codex Desktop 写入会话，**不会自动接管对方的会话**。桌面版能读取项目历史，不代表它一定支持外部 IPC 写入。

推荐使用专门的 macOS 账号、独立飞书应用和专属项目目录。只读沙箱、行为提示和内容检查都可能有遗漏。请勿把桥接直接开放给整个企业，也不要把无权交给模型的资料放进项目。Mac 休眠、关机、断网或用户退出图形会话后无法实时处理问题。

## 飞书应用

1. 在[开发者后台](https://open.feishu.cn/app)创建企业自建应用并启用机器人。先把可用范围设为本人。若没有创建权限，找应用管理员配置。
2. 安装飞书 CLI，使用独立 profile 配置该应用。创建全新应用可以改用 `lark-cli config init --new --name feishu_bridge`。已有同名 profile 时不要重复初始化。App Secret 只输入飞书 CLI 的凭证流程，严禁放进仓库、聊天、命令行参数或截图。

   ```bash
   npm install -g @larksuite/cli
   lark-cli config init --name feishu_bridge
   lark-cli --profile feishu_bridge auth status --json --verify
   ```

   在本机确认 `identities.bot.status` 为 `ready`、`verified` 为 `true`。此命令的原始输出含身份信息，请勿贴到 Issue。桥接使用 `--as bot`，不需要授权用户 OAuth。

3. 应用身份申请 `im:message.p2p_msg:readonly` 和 `im:message:send_as_bot`。事件与回调选择长连接接收，订阅 `im.message.receive_v1`。若保存设置时平台要求应用已连接，在另一个终端运行以下命令，见到 ready 后保存设置。保存完成后按 Ctrl+C 退出临时监听。

   ```bash
   lark-cli --profile feishu_bridge event consume im.message.receive_v1 --as bot
   ```

4. 在飞书后台发布版本并等待必要审核。确认可用人员和权限已生效。临时监听不会回答问题，旧消息也不会自动重放。正式安装后请发新消息。

## 从源码安装

先按[首页](../README.zh-CN.md#快速开始)获取当前版本。后续命令均在稳定的仓库根目录执行，避免把服务指向插件缓存或临时目录。建议路径 `~/Developer/feishu-codex-bridge`。

```bash
python3 --version
node --version
codex --version
codex login status
lark-cli --version
python3 scripts/setup.py --prepare --profile feishu_bridge
python3 scripts/setup.py --register-project
python3 scripts/setup.py --doctor
```

- 需要 Python 3.11+ 和可从终端调用的 Codex CLI。若尚未登录，先执行 `codex login`。检查 `python3`、`codex` 和 `lark-cli` 是否来自预期环境。
- `--prepare` 首次创建权限为 600 的 `config.json` 和项目指令。再次执行保留已有文件，传入不同的 profile 会停止。默认不开启附件，不写全局 Codex 配置。
- `--register-project` 使用绝对路径查找已有项目，仅在找不到时创建。匹配到多个项目时请在 Codex 中消除歧义。也可以在桌面端手动添加该目录。此步骤不调用模型。
- `--check` 检查安装前置条件，`--doctor` 额外检查当前目录的服务和该飞书应用的事件消费者。后者可能来自同一应用的其他进程，最终以私聊验收为准。JSON 的 `ok` 表示没有阻断项，运行状态仍可能为 `warn`。
- 配置路径优先级为 `--config`、环境变量 `FEISHU_CODEX_CONFIG`、仓库的 `config.json`。其他私有配置请放在仓库外。项目相对路径按仓库根目录解析。一个目录只运行一套桥接，不要在同一目录交替使用不同应用。

在安装前检查配置。空白 `model` 使用当前 Codex 默认模型，`reasoning_effort` 默认为 `medium`。模型和推理档位需在当前账号上可用。诊断只确认账号和连接，实际生成用下面的提问验证。

### 限制提问人

`allowed_sender_ids` 是真人发送者列表，适用于私聊、桌面模式的群聊和文档评论。留空时，允许已发布可用范围内、能触达对应入口的用户。建议首次试用将应用限制为自己，并在知道所用应用下的 open ID 后再配置白名单。

```json
{
  "allowed_sender_ids": ["ou_REPLACE_WITH_YOUR_APP_SCOPED_ID"]
}
```

此处只展示需要修改的字段。别用另一个应用下的 open ID，也不要填聊天 ID。名单外的提问会被忽略，已排队的相关投递暂停。恢复名单后可能继续投递。`owner_open_id` 仅用于显示名回退，不能授予权限。机器人之间的通信有独立开关与名单。

### 启动并验收

```bash
python3 scripts/setup.py --install
python3 scripts/setup.py --doctor
```

服务使用当前用户的 `~/Library/LaunchAgents/<launchd_label>.plist`，用户登录 macOS 后由 launchd 拉起。启动后可能需等几秒再检查。先发送 `/ping`，再发产品问题和省略上下文的追问，最后用 `/new` 切换。核对飞书回信以及 Codex 项目中的两轮输入、答复与会话归属。`/ping` 和 `/help` 由桥接本地处理，不能证明模型正常。

文字模式对每条消息启动短期 app-server，复用该聊天的持久会话。桥接要求只读、禁用沙箱网络，并在文字轮次中传入空的执行环境列表，关闭应用、插件、Shell、浏览器等能力。还会检查用户与项目配置，仅在桥接子进程中逐个禁用启用中的自定义 MCP 服务并复查。无法确认时不会提交问题。模型推理和飞书 API 仍需要网络。请勿在模型作答时从桌面并发写入同一会话。会话中含有上文，切换话题时可直接发送 `/new 下一题`、`新会话：下一题` 或 `重新开始`。清空飞书聊天窗口不会清空路由。

## 文档评论

可选，默认关闭。建议先只开评论文字，不让机器人读取正文。

| 需要 | 操作 |
| --- | --- |
| 收到提问并回复 | 应用身份申请 `docs:document.comment:read`、`docs:document.comment:create`，订阅 `drive.notice.comment_add_v1`，发布并确认机器人可访问测试文档和评论 |
| 结合 Docx 正文回答 | 另开 `docx:document:readonly`，确认文档有权交给模型，再开启 `comment_read_body` |
| 验证本机 CLI | 执行下面的 schema 命令。官方 CLI 从 [v1.0.99](https://github.com/larksuite/cli/releases/tag/v1.0.99) 收录该事件，已用 1.0.102 验证。旧版可执行 `lark-cli update` |

```bash
lark-cli event schema drive.notice.comment_add_v1 --json
```

修改 `config.json` 中的对应字段。

```json
{
  "comment_events_enabled": true,
  "comment_read_body": false,
  "event_cli": "lark-cli"
}
```

重新执行 `--install` 和 `--doctor`，确认 `im-listener` 与 `comment-listener` 同时可见。旧配置保留原行为，桌面模式缺少 `comment_read_body` 时会尝试读取 Docx 正文。若之前使用过临时编译版，验证新 CLI 后将 `event_cli` 改回 `lark-cli`。此字段同时用于两种事件监听。自定义路径请填绝对路径。

**验收** 在一份专用测试文档中新发一条明确 @ 机器人的问题。普通编辑、未 @ 的评论和机器人自身评论不会触发问答。局部评论原地回复，全文评论会创建一条标注原评论编号的新评论，已解决评论等情况可能改为私聊。仅 Docx 支持正文读取，无法取得正文时按评论文字回答。长文只向模型提供前 10 万字符。同一评论下的后续 @ 使用同一会话。若曾启用正文再关闭，旧会话和历史文件仍可能含原文，收紧范围后请改用新的评论串并检查旧待发记录。

## 安装插件

插件是可选的安装向导，后台服务仍从稳定目录运行。首次安装时，在仓库根目录运行以下命令。

```bash
./install.command
```

在 Codex 中找到「飞书接入 Codex」，运行设置向导。若已配置同名源，脚本不会自动切换分支。用 `codex plugin marketplace list` 核对来源，或直接使用上面的源码步骤。新安装默认使用 `main`。需要特定分支或标签时，可在首次安装时运行 `./install.command --ref <分支或标签>`。飞书扫码和组织审批由相应人员完成。

## 故障定位

先用 `python3 scripts/setup.py --doctor --json`。这份报告只显示检查项、状态和处理建议。不要粘贴原始配置、事件、会话记录或日志。

| 症状 | 排查顺序 |
| --- | --- |
| `text-mode` 失败 | 检查 Codex CLI 的 app-server 选项和本机 MCP 配置。若管理员强制启用工具，先咨询管理员，避免直接修改全局配置 |
| `project` 失败 | 确认生成了项目指令，运行 `--register-project`，检查是否存在多个同路径项目。旧版 CLI 可能不支持项目接口 |
| `desktop-ipc` 失败 | 仅桌面模式需要。检查应用登录和握手，残留的 socket 文件本身不能证明可连接 |
| `bot` 或 `im-event` 失败 | 确认 profile 和机器人身份。检查 `event_cli` 在 LaunchAgent 的 PATH 中是否可用 |
| `service` 或监听提示 | 等几秒再运行诊断，检查是否有其他同名服务、另一个桥接或未完成的版本发布。在本机查看 `logs/bridge.stderr.log` |
| `/ping` 无回复 | 检查应用可用范围、发送者名单、私聊接收与发送权限、事件订阅和网络。只测试新消息 |
| `/ping` 成功，提问无回复 | 检查 `codex login status`、账号用量、模型档位、项目归属、同一会话的写入冲突和待发队列 |
| 文档评论未返回 | 先确认监听、发布和 @ 方式，再确认机器人对该文档及评论的权限。检查脱敏错误码。旧评论不会自动补推 |
| 桌面模式等待审核 | 在原生会话里审核对应编号的请求或答复。飞书聊天内容不能代替机主同意 |

## 升级与卸载

仓库已改名为 `bearea/feishu-codex-bridge`。原安装目录、插件 ID 和市场名称可以继续使用。不要重命名已登记的本地项目或移动运行中的服务目录。先用 `git remote -v` 检查来源。仅当 `origin` 指向本项目原官方 HTTPS 地址时，才使用下面的命令更新地址，自己的 Fork 请保留原设置。

```bash
git remote set-url origin https://github.com/bearea/feishu-codex-bridge.git
```

更新前备份私有文件，确认工作区改动和上游分支。此前从预览分支试装的用户可在干净工作区用 `git fetch origin` 和 `git switch main` 切回默认分支。不要把 `config.example.json` 整份覆盖旧配置。

```bash
git status --short --branch
git pull --rebase
python3 scripts/setup.py --check
python3 scripts/setup.py --install
python3 scripts/setup.py --doctor
```

`--install` 会重建并加载当前仓库的服务；若同名服务属于其他目录，工具会停止操作。迁移模式时先停止原服务，确认没有待审、待投递消息。建议为新模式准备单独的目录和项目。旧模式的 `.state/` 和文字模式的 `.state/app-server/` 不共用会话映射和发送队列，切回原模式可能恢复原待发任务。

只卸载常驻服务用 `python3 scripts/setup.py --uninstall`。也安装了向导时，可用 `./uninstall.command` 依次卸载常驻服务和插件。仅移除插件不会停掉服务。插件源升级使用 `codex plugin marketplace upgrade feishu-codex-bridge`，它不会替换稳定目录的服务代码。

卸载保留配置、日志、会话、项目、附件、手动启用的全局 MCP 与权限配置、飞书应用。清理前请自行确认保留范围。不要把工作目录整体公开上传。
