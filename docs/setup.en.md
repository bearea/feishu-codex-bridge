**English** · [简体中文](setup.md)

# Setup, troubleshooting and upgrades

[Home](../README.md) · [Example configuration](../config.example.json) · [Desktop mode](desktop.en.md) · [Test results](verification.en.md)

## Choose a mode

Start with `app-server` for text questions. It runs the Codex CLI on your Mac and keeps a persistent thread for each chat. For configurations that omit `backend`, the bridge preserves the original `desktop` behavior. Each mode has its own thread mappings and queue. A Desktop client that can display a thread may still reject external writes.

Use a separate macOS account, a dedicated bot and a dedicated project if possible. Keep the Mac awake and online with your desktop session signed in. The read-only sandbox and content checks have limits. Restrict the app’s audience and only use material you have permission to share with your configured model.

## Configure Feishu

1. In the [Feishu developer console](https://open.feishu.cn/app), create a custom enterprise app, enable its bot and initially limit availability to yourself. Ask your app administrator if you lack permission to create an app.
2. Give the app a dedicated CLI profile. Skip initialization if the profile already exists. If you want the CLI to create a new app instead, use `lark-cli config init --new --name feishu_bridge`. Enter the app secret only in the CLI credential flow. Keep it out of Git, chat, command arguments and screenshots.

   ```bash
   npm install -g @larksuite/cli
   lark-cli config init --name feishu_bridge
   lark-cli --profile feishu_bridge auth status --json --verify
   ```

   Check locally that `identities.bot.status` is `ready` and the bot is marked `verified`. This output contains identifying data. Keep it private. The service uses `--as bot` and needs no user OAuth grant.
3. Grant the app the bot scopes `im:message.p2p_msg:readonly` and `im:message:send_as_bot`. In Events & Callbacks, choose a long connection and subscribe to `im.message.receive_v1`. If the console requires an active connection before saving, run this temporary listener in a second terminal.

   ```bash
   lark-cli --profile feishu_bridge event consume im.message.receive_v1 --as bot
   ```

   Wait for the ready signal, save the subscription and stop the listener with **Ctrl+C**. It only listens. It cannot reply to a question.
4. Publish the app version and complete any required approval. Check its audience and granted permissions. Send a **new** message once the bridge is running. Previous messages are not replayed.

## Install from source

Follow the [quick start](../README.md#quick-start) to clone the repository. Keep it in a stable directory such as `~/Developer/feishu-codex-bridge`. Run all remaining commands at the repository root. Avoid plugin caches and temporary folders because the service needs this directory after login.

```bash
python3 --version
node --version
codex --version
codex login status
lark-cli --version
python3 scripts/setup.py --prepare --profile feishu_bridge
python3 scripts/setup.py --register-project
python3 scripts/setup.py --doctor --json
```

- Use Python 3.11 or later. Check that `python3`, `codex` and `lark-cli` resolve to the expected programs. Use `codex login` if needed.
- `--prepare` creates `config.json` with file mode `0600` and writes project instructions. Repeating it preserves the files and refuses a mismatched profile. A new text installation leaves global Codex settings and attachment tools alone.
- `--register-project` matches the exact absolute directory. It creates a project only if none exists. Resolve multiple matches in Codex. You can also add the folder manually in Desktop. Registration uses no model call.
- `--check` checks prerequisites. `--doctor` also checks the service for this checkout and active event consumers for the app. Another consumer can satisfy the listener check. Verify delivery with an actual DM.
- In the JSON report, `ok: true` means there are no blocking failures. Check for `warn` items too. Map the IDs to the [troubleshooting table](#troubleshooting) if the Chinese hints are unfamiliar.

The configuration path is taken from `--config`, then `FEISHU_CODEX_CONFIG`, then the checkout’s `config.json`. Keep other private configurations outside the repository. Relative project paths resolve from the repository root. Use a separate checkout for each app.

An empty `model` selects the current Codex default. The default `reasoning_effort` is `medium`. Check that your account supports the chosen model and effort. The account check alone cannot confirm that a model will answer a question.

### Restrict senders

`allowed_sender_ids` applies to human senders in DMs, desktop group chats and document comments. An empty list accepts anyone who can reach that entry point within the published app scope. Start with a private app. When you know your open ID for this specific bot app, edit just this field in `config.json`.

```json
{
  "allowed_sender_ids": ["ou_REPLACE_WITH_YOUR_APP_SCOPED_ID"]
}
```

A chat ID or an open ID from another app will not work. Messages from unlisted senders are ignored. Pending deliveries to them pause and can resume if you restore access. `owner_open_id` is a fallback for display names only. Bot-to-bot messages have separate controls.

### Start and verify

```bash
python3 scripts/setup.py --install
python3 scripts/setup.py --doctor --json
```

The service runs under your account through `~/Library/LaunchAgents/<launchd_label>.plist`. It starts when you sign in. Allow a few seconds for the listeners to connect, then check `service` and `im-listener`.

Send `/ping`, the [two example questions](../README.md#3-start-the-service-and-try-a-follow-up) and `/new` as separate messages. Verify the replies in Feishu and both questions and answers in one Codex project thread. Send another question after `/new` to confirm the thread changed. The bridge answers `/ping` and `/help` locally. They test delivery only. English questions are supported, but local Codex instructions can affect the reply language.

Text mode starts a short-lived app-server for each turn. It requests read-only access with sandbox networking disabled, supplies an empty execution environment list and disables capabilities including apps, plugins, shell and browser use. It checks user and project settings, disables active custom MCP servers in the child process and verifies the result before sending the question. Model inference and Feishu APIs still require a network connection.

Avoid writing to the same thread from Desktop while a turn is in progress. To change topics, send `/new` or `/new How should I test the checkout page?`. Clearing the chat window in Feishu leaves the thread mapping intact.

## Document comments

Comments are off by default. Start with comment text alone. This path still needs [end-to-end testing](verification.en.md#limits).

| Goal | Required setup |
| --- | --- |
| Receive and reply to a mention | Grant `docs:document.comment:read` and `docs:document.comment:create` as the app. Subscribe to `drive.notice.comment_add_v1`, publish and give the bot access to the test document and comments. |
| Include the document body | Grant `docx:document:readonly` and enable `comment_read_body` only if you may share that document with the model. |
| Check CLI compatibility | Run the schema command below. The official CLI added this event in [v1.0.99](https://github.com/larksuite/cli/releases/tag/v1.0.99). We checked 1.0.102. For older installations, run `lark-cli update`. |

```bash
lark-cli event schema drive.notice.comment_add_v1 --json
```

Update the corresponding fields in `config.json`.

```json
{
  "comment_events_enabled": true,
  "comment_read_body": false,
  "event_cli": "lark-cli"
}
```

Run `--install` and `--doctor --json` again. Look for both `im-listener` and `comment-listener`. A legacy desktop configuration with no `comment_read_body` field attempts to read the Docx body. If you used a temporary custom build, verify the official CLI before switching `event_cli` back to `lark-cli`. This setting controls both listeners. Use an absolute path for a custom binary.

On a dedicated test document, **mention the bot explicitly in a new comment**. Ordinary edits, comments without a mention and the bot’s own messages should have no effect. Inline comments receive a reply in place. A document-wide comment gets a new comment referencing the original number. A resolved comment may result in a DM.

Only Docx bodies are supported. If a body is unavailable, the bridge uses the comment alone. At most the first 100,000 characters of a document are included. Follow-up mentions in the same comment thread reuse the Codex thread. Turning off body access leaves existing history intact. Start a new comment thread and check pending replies after tightening access.

## Optional setup assistant

Run `./install.command` at the repository root. In Codex, open **飞书接入 Codex** and run the setup assistant in Chinese. The service still runs from a stable checkout. You can use the source installation above without installing the plugin.

A fresh plugin install uses `main`. You can specify `./install.command --ref <branch-or-tag>` on first install. An existing source with the same name is preserved. Check it with `codex plugin marketplace list`. Account owners and administrators complete any required Feishu sign-in and approval steps.

## Troubleshooting

Run `python3 scripts/setup.py --doctor --json` first. Review the failed or warning checks before sharing a summary. Keep raw configurations, events, chat transcripts and logs private.

| Symptom or check | What to do |
| --- | --- |
| `macOS` or missing executable | Sign in to the Mac desktop and check that Python, Node.js, Codex and the Feishu CLI are available to the service. |
| `config` or `workspace` | Check the chosen path and profile. Run `--prepare` and keep the generated project instructions. |
| `text-mode` | Check app-server support and effective MCP settings. If tools are required by policy, ask your administrator about compatibility. |
| `codex-account` or `project` | Run `codex login status`, check the project folder, then run `--register-project`. Resolve duplicate matches. Older CLIs may lack project support. |
| `desktop-ipc` | Desktop mode requires a successful handshake. Check the app version and sign-in. A leftover socket file is insufficient. |
| `permissions` or `attachments` | Review your [desktop permission profile and MCP registration](desktop.en.md). Check the project, Python executable and bot profile. |
| `bot`, `im-event` or `comment-event` | Check the profile, bot identity and event schema. Make sure the LaunchAgent can locate `event_cli`. |
| `service`, `event-status` or a listener warns | Wait a few seconds and check again. Look for a second bridge, a conflicting service label or an unpublished version. Inspect `logs/bridge.stderr.log` locally. |
| No reply to `/ping` | Send a fresh DM. Check the app audience, sender list, DM scopes, subscription and network. |
| `/ping` works, but questions go unanswered | Check Codex sign-in, usage limits, model and effort, project ownership, concurrent writers and the delivery queue. |
| No comment reply | Check the listener, published event, explicit mention and bot access to both the document and the comment. Review the error code locally. |
| Waiting for desktop review | Review the numbered request or reply in the native Codex thread. A Feishu message cannot grant owner approval. |

## Upgrade and uninstall

The GitHub repository is now `bearea/feishu-codex-bridge`. Keep the existing installation path, registered project, plugin ID and marketplace name. Check `git remote -v`. Run this command **only** if `origin` points to the former official HTTPS URL. Keep your own fork’s remote intact.

```bash
git remote set-url origin https://github.com/bearea/feishu-codex-bridge.git
```

Back up your private files and check for local changes and the correct upstream. To return from a preview branch, use `git fetch origin` and `git switch main` in a clean checkout. Merge new settings individually to preserve your configuration.

```bash
git status --short --branch
git pull --rebase
python3 scripts/setup.py --check
python3 scripts/setup.py --install
python3 scripts/setup.py --doctor --json
```

The installer rebuilds and loads this checkout’s service. It stops if another directory owns the same service label. Before changing modes, stop the old service and check pending reviews and deliveries. Use a separate project and checkout for each mode. Desktop state in `.state/` and text state in `.state/app-server/` have separate routes and queues. Returning to an earlier mode can resume its pending deliveries.

- **Remove the service** with `python3 scripts/setup.py --uninstall`.
- **Remove the service and assistant** with `./uninstall.command`. Removing only the plugin leaves the service running.
- **Update the plugin source** with `codex plugin marketplace upgrade feishu-codex-bridge`. Update the checkout separately to upgrade the running bridge.

Uninstalling preserves settings, logs, sessions, projects, attachments, manual MCP and permission settings, and the Feishu app. Review these locally before cleanup. Never upload the entire working directory.
