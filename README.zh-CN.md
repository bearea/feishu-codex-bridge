[English](README.md) · **简体中文**

# Feishu Codex Bridge · 飞书接入 Codex

在飞书私聊里发一个产品问题，Mac 上的 Codex 会回答并记住上下文。继续在手机上追问，回到 Mac 后可以在对应的 Codex 项目里查看整段对话。

[快速开始](#快速开始) · [安装与排障](docs/setup.md) · [桌面高级功能](docs/desktop.md) · [实测记录](docs/verification.md)

![飞书两轮问答实测。首轮询问未支付订单的关闭时间，追问提前付款的结果。两轮均回到同一条 Codex 会话。](docs/media/feishu-codex.gif)

[中文 MP4](docs/media/feishu-codex.mp4) · [英文译版](docs/media/feishu-codex-en.mp4) · 18 秒，静音。录制的是从真实私聊与 Codex 会话读取数据的脱敏视图，已压缩等待时间。画面中的双栏用于演示，安装后使用你自己的飞书和 Codex。

## 先看看是否适合你

- 在路上梳理验收条件、讨论产品规则，或在文档里 @ 机器人提问。Mac 需要登录、联网且保持唤醒。飞书使用长连接，无需公网服务器。
- **建议先只开放给自己。** 默认接受应用可用范围内的私聊，也可用[发送者名单](docs/setup.md#限制提问人)进一步限制。问题会送往你配置的 Codex 模型，在本机保留会话和投递状态。请用不含公司资料、凭证或个人信息的示例试用。
- 本项目为独立的 macOS 实验项目。需要已登录的 Codex CLI、Python 3.11+、Node.js、飞书 CLI 和一个可配置的飞书企业自建应用。企业可能要求管理员审核。

| 选择 | 适合的需求 | 边界 |
| --- | --- | --- |
| **文字问答** `app-server` | 新安装默认。私聊、追问、重置、可选文档评论 | 本机 Codex app-server 负责生成。不开启群聊、附件、操作审批和跨会话检索。需要人工审核的内容不外发 |
| **桌面模式** `desktop` | 需要原生桌面写入、机主审核、代回复或按需读取附件 | 依赖未公开的 Desktop IPC，先检查握手。已有配置未写 `backend` 时沿用此模式，不自动切换 |

## 快速开始

### 1. 准备飞书机器人

在[飞书开放平台](https://open.feishu.cn/app)为企业自建应用开启机器人，配置长连接接收 `im.message.receive_v1`，申请应用身份的 `im:message.p2p_msg:readonly` 和 `im:message:send_as_bot`。发布版本并确认本人可用。若保存长连接时提示未连接，见[首次配置](docs/setup.md#飞书应用)。

已有可用的机器人 profile 可跳过下方初始化，后续用自己的名称替换 `feishu_bridge`。凭证只交给飞书 CLI。

```bash
npm install -g @larksuite/cli
lark-cli config init --name feishu_bridge
```

### 2. 登记项目并检查

首次安装请克隆仓库。已下载最新版时，在仓库根目录从 `--prepare` 开始。已有旧版请先看[升级说明](docs/setup.md#升级与卸载)。

```bash
git clone https://github.com/bearea/feishu-codex-bridge.git
cd feishu-codex-bridge
python3 scripts/setup.py --prepare --profile feishu_bridge
python3 scripts/setup.py --register-project
python3 scripts/setup.py --doctor
```

`--prepare` 会生成私有配置和 `feishu-message` 目录，默认不改全局 Codex 配置。首次安装前，服务和监听显示「提示」是正常的。有「失败」先按提示修复。若希望由 Codex 引导操作，可用[安装插件](docs/setup.md#安装插件)。

### 3. 启动并发第一条消息

```bash
python3 scripts/setup.py --install
python3 scripts/setup.py --doctor
```

等待 `service` 和 `im-listener` 通过后，在自己的机器人私聊里依次发送下面的消息。

| 发给机器人 | 应看到的结果 |
| --- | --- |
| `/ping` | 收到「桥接在线」。这一步不消耗模型调用 |
| 订单提交后 15 分钟未支付就关闭。14:10 下单，几点关闭？ | 仍未付款时 14:25 关闭 |
| 如果 14:24 支付成功呢？ | 结合上一轮规则回答，不会因未支付而关闭 |
| `/new` 或 `重新开始` | 下一题进入新的 Codex 会话，原记录保留 |

`/help` 可查看用法。只想停止后台服务时运行 `python3 scripts/setup.py --uninstall`，本地资料会保留。

## 继续使用或参与开发

[配置文档评论和访问范围](docs/setup.md#文档评论) · [排查没有回复](docs/setup.md#故障定位) · [升级和卸载](docs/setup.md#升级与卸载) · [变更记录](CHANGELOG.md#简体中文) · [路线图与待验证场景](docs/optimization-plan.md#后续验证与贡献) · [贡献指南](CONTRIBUTING.zh-CN.md)

欢迎分享你的 macOS、Codex CLI 和飞书 CLI 版本，以及首次卡住的步骤。提交问题前请先删掉私有信息。项目采用 [MIT 许可](LICENSE)。
