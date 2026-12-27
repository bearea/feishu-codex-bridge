# Feishu Codex Bridge

Ask a product question in a Feishu direct message and follow up from your phone. Your Mac runs the Codex session, sends the answer back to Feishu and keeps both turns in a local Codex project.

[简体中文](README.md) · [Setup and troubleshooting in Chinese](docs/setup.md) · [Test notes](docs/verification.md) · [Contributing](CONTRIBUTING.md)

![Two live Feishu messages and their matching Codex turns in a redacted recording](docs/media/feishu-codex.gif)

[18-second MP4](docs/media/feishu-codex.mp4). The recording uses a redacted view of real Feishu messages and Codex history, with waiting time shortened. The split screen is a recording aid. You use your own Feishu and Codex clients.

> **First question** — An unpaid order closes after 15 minutes. I placed it at 14:10. When does it close?
>
> **Codex** — At 14:25 if unpaid.
>
> **Follow-up** — What if I paid at 14:24?
>
> **Codex** — The payment was on time, so the order stays open.

## What you need

An awake, online Mac with a logged-in GUI session, Python 3.11+, Node.js, a signed-in Codex CLI and a Feishu custom app. The bot receives events over a persistent connection. No public webhook is needed. The live test covered the app owner's Feishu account. Other tenants and international Lark deployments may differ.

Start with a private test bot available only to you. The configured model receives your questions. Local sessions, the delivery queue and logs can contain private data. Use synthetic examples first.

## Quick start

1. In the [Feishu developer console](https://open.feishu.cn/app), enable the bot capability for an enterprise custom app. Choose long connections, subscribe to `im.message.receive_v1`, and grant **bot** scopes `im:message.p2p_msg:readonly` and `im:message:send_as_bot`. Publish the app version and check availability. An administrator may need to approve it.
2. Configure the app in the Feishu CLI. Skip initialization if a profile already exists and substitute its name below. Keep app secrets out of chat, shell arguments and Git.

```bash
npm install -g @larksuite/cli
lark-cli config init --name feishu_bridge
```

3. Clone the repository, prepare a private workspace, and register or reuse the exact Codex project root. For an existing installation, follow the [upgrade notes](docs/setup.md#升级与卸载).

```bash
git clone https://github.com/bearea/feishu-codex-bridge.git
cd feishu-codex-bridge
python3 scripts/setup.py --prepare --profile feishu_bridge
python3 scripts/setup.py --register-project
python3 scripts/setup.py --doctor --json
```

4. Fix any `fail` items. Service and listener warnings are expected before installation. If the console needs a connection during setup, run `lark-cli --profile feishu_bridge event consume im.message.receive_v1 --as bot` temporarily in a separate terminal. Stop it before starting the bridge.

```bash
python3 scripts/setup.py --install
python3 scripts/setup.py --doctor --json
```

5. Check `service` and `im-listener`, then DM the bot. Send `/ping` to test delivery, ask the two sample questions above and check the thread in the `feishu-message` project. Use `/new` to start fresh without deleting history. `/help` lists the controls in Chinese.

Run `python3 scripts/setup.py --uninstall` to remove this checkout's LaunchAgent. Your configuration, local state, logs and conversations are kept.

## Modes and limitations

- New installs use **app-server**. Codex runs the text turn on the Mac with read-only settings. Sensitive requests and flagged replies are withheld. The bridge does not switch to another backend automatically. Avoid editing the same thread in Desktop during an active turn.
- Older configurations without `backend` retain **desktop** mode. It needs a compatible Desktop IPC handshake for native owner reviews and optional group, attachment or manual-reply features. A socket file on disk is insufficient. The tested desktop build rejected this handshake.
- Optional document comments require explicit bot mentions, a supported CLI, comment permissions and document access. With `comment_read_body: false`, only the comment is fetched. Enable body access only for documents you are allowed to send to your model.
- An empty `allowed_sender_ids` accepts all eligible users within the app's published scope. To narrow access, list the senders' bot-app-scoped open IDs. Never post these IDs in an issue.

This is an independent, experimental macOS project, distributed under the [MIT license](LICENSE).
