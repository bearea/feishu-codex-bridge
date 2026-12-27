**English** · [简体中文](CONTRIBUTING.zh-CN.md) · [Home](README.md)

# Contributing to Feishu Codex Bridge

You can run the tests without Feishu credentials. If you already run the bridge, use a separate checkout so a development change cannot take over your service.

## Good first contributions

- **Try the [setup guide](docs/setup.en.md) on another Mac.** Tell us the first step that differed from the instructions, the versions involved and whether `/ping`, your first question and a follow-up received replies.
- **Reproduce a compatibility issue.** Start with a failing test using fictional CLI output or app-server frames. Disconnect recovery, localized prompts and migration from older configurations are useful cases.
- **Improve the guides.** Check the [verified environments](docs/verification.en.md). Include versions and reproducible steps. Keep the English and Chinese guides consistent on defaults, limits and commands.

## Testing priorities

| Area | Evidence that helps |
| --- | --- |
| Fresh installation | Time from setup to the first reply and any blocker. Try a private app first, then check the follow-up and reset. |
| Document comments | With permission, use a dedicated document to check explicit mentions, body access, inline replies and resolved comments. Confirm that ordinary edits and the bot’s own messages are ignored. |
| Desktop compatibility | Record the build and the outcome of the handshake, writes, approvals, refusals and recovery after a restart separately. |
| Other regions and languages | Check the domain, available app scopes, CLI sign-in and reply language. Keep international Lark reports separate from Feishu tests. |

## Run the checks

Create a branch in your fork and use Python 3.11 or later. The automated suite uses the Python standard library and temporary state. The installer test requires zsh.

```bash
python3 -m compileall -q *.py scripts tests
python3 -m unittest discover -s tests -v
zsh -n install.command
zsh -n uninstall.command
```

In a pull request, describe the behavior change, the checks you ran and any untested cases. For routing, approvals or permissions, add at least one test for a request that must be denied.

Review `git diff --cached` before committing. Keep private configurations, logs, Feishu IDs, document tokens, attachments and unredacted recordings out of Git and public issues. Use fictional examples to report possible data exposure.

## Code map

| Files | Responsibility |
| --- | --- |
| `scripts/setup.py`, `bridge_config.py` | Checks, settings, project registration and the LaunchAgent |
| `bridge.py` | Event handling, routing, delivery and desktop reviews |
| `codex_rpc.py`, `text_session.py` | App-server protocol and persistent text threads |
| `desktop_ipc.py`, `manual_reply.py` | Native desktop threads and manual replies from the owner |
| `comment_channel.py`, `bot_channel.py` | Document comments and bot-to-bot messages |
| `privacy.py`, `attachment_store.py`, `attachment_mcp.py` | Content checks and on-demand file retrieval |
