**English** · [简体中文](README.zh-CN.md)

# Feishu Codex Bridge

Message Codex from your phone in a **Feishu DM**. Ask a follow-up without repeating the details. When you get back to your Mac, both turns are in the same Codex thread.

The bridge runs on macOS and keeps a connection open to Feishu. No public webhook required.

[Quick start](#quick-start) · [Setup and troubleshooting](docs/setup.en.md) · [What we tested](docs/verification.en.md) · [Contributing](CONTRIBUTING.md)

![An order placed at 14:10 expires at 14:25. A follow-up about paying at 14:24 shows that Codex remembers the 15-minute rule.](docs/media/feishu-codex-en.gif)

[Watch the 18-second replay](docs/media/feishu-codex-en.mp4) · [Original in Chinese](docs/media/feishu-codex.mp4)

This is a translated replay of a real conversation, with private details removed and waits shortened. The split screen shows the same exchange in Feishu and Codex.

## Before you start

- **Mac** — Keep it awake, online and signed in to a macOS desktop session. You’ll need Python 3.11+, Node.js with npm and a signed-in Codex CLI.
- **Feishu** — A custom enterprise app with a bot. Your organization may require admin approval. We tested Feishu. International Lark remains unverified.
- **Privacy** — Start with a bot available only to you. By default, anyone in the app’s audience can ask questions unless you [restrict senders](docs/setup.en.md#restrict-senders). Your model receives each question. Local history, logs and pending replies can contain private data.

## Quick start

### 1. Set up a private bot

In the [Feishu developer console](https://open.feishu.cn/app), enable the bot for your custom app. Install the Feishu CLI and configure a profile for the app. If you already have one, skip initialization and replace `feishu_bridge` throughout.

```bash
npm install -g @larksuite/cli
lark-cli config init --name feishu_bridge
```

Grant the bot `im:message.p2p_msg:readonly` and `im:message:send_as_bot`. Choose a long connection and subscribe to `im.message.receive_v1`. Publish the app version and confirm you can message the bot. If the console requires an active connection first, [start a temporary listener](docs/setup.en.md#configure-feishu).

### 2. Register the Codex project

Clone into a permanent location. If you’re [upgrading](docs/setup.en.md#upgrade-and-uninstall), keep your existing checkout.

```bash
git clone https://github.com/bearea/feishu-codex-bridge.git
cd feishu-codex-bridge
python3 scripts/setup.py --prepare --profile feishu_bridge
python3 scripts/setup.py --register-project
python3 scripts/setup.py --doctor --json
```

This creates a private `config.json` and registers or reuses the `feishu-message` project. Fix any `fail` checks. Service and listener warnings are expected before installation.

### 3. Start the service and try a follow-up

```bash
python3 scripts/setup.py --install
python3 scripts/setup.py --doctor --json
```

Once `service` and `im-listener` show `ok`, send each message separately in a direct chat with your bot.

| Send in Feishu | What to look for |
| --- | --- |
| `/ping` | `桥接在线` means the bridge is online. This check uses no model call. |
| Unpaid orders close after 15 minutes. I ordered at 14:10. When will it close? | At 14:25 if it’s still unpaid. |
| What if I paid at 14:24? | Payment was on time. Codex carries over the 15-minute rule. |
| `/new` | The next question starts a new thread. The previous thread stays in your project. |

Open `feishu-message` in Codex to check both turns. You can ask in English. Local Codex instructions may affect the reply language. Built-in replies such as `/help`, the setup assistant and diagnostic hints are in Chinese. See the [English troubleshooting table](docs/setup.en.md#troubleshooting) for each check ID.

To stop the background service, run `python3 scripts/setup.py --uninstall`. Your configuration and conversations stay on disk.

## What the bridge can do

- **Text mode** (`app-server`) is the default for new installs. It runs read-only question answering, keeps context per chat and withholds flagged content. [Document comments](docs/setup.en.md#document-comments) are optional. Groups, attachments and owner approvals require desktop mode.
- **[Desktop mode](docs/desktop.en.md)** (`desktop`) uses a private Codex Desktop protocol. Older configurations without a `backend` field keep this mode. The tested Desktop build rejected the handshake. Check compatibility before installing. The bridge never switches modes automatically.

## Help test the bridge

Tried it on another Mac? A report of where setup first stalled, with your macOS and CLI versions, is especially useful. [See the contribution guide](CONTRIBUTING.md) for ways to test without a live bot. Keep credentials, IDs and conversations out of public issues.

[Optional setup assistant](docs/setup.en.md#optional-setup-assistant) · [Change log](CHANGELOG.md) · [MIT license](LICENSE) · Independent, experimental macOS project
