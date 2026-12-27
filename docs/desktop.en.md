**English** · [简体中文](desktop.md)

# Desktop mode and advanced features

[Home](../README.md) · [Setup](setup.en.md) · [Test results](verification.en.md)

## When to use desktop mode

Start with text mode for questions from your phone. Desktop mode lets Codex Desktop generate answers, ask the Mac owner for approval in a native thread and recognize manual replies from the owner.

**The Desktop build we tested rejected the connection.** This mode depends on a private local IPC protocol. A successful test on one version cannot establish compatibility with another. Check the handshake and a real message after any upgrade. Before changing modes, stop the previous service and inspect its queue. Separate checkouts are recommended.

1. In `config.json`, set `"backend": "desktop"` and check `lark_profile` and `bot_display_name`. Leave groups, attachments and comments off for the first test.
2. Open Desktop and sign in. Check that `codex` runs in your terminal. The default application identifier is `com.openai.codex`. The project root must match the resolved absolute path of `project_dir`.
3. Run `python3 scripts/setup.py --prepare`, followed by `--register-project` and `--doctor --json`. Install only after `desktop-ipc` passes and all other blocking failures are resolved.
4. Run `python3 scripts/setup.py --install`. Ask a question in a DM, check for a native thread and a reply, ask a follow-up, then send `/new` to test a new thread. Test each new entry point separately.

## Thread ownership and review

A separate app-server uses `project/list` to find the project and `thread/start` to create an empty thread there. Desktop takes ownership of writes. The bridge submits a question through `thread-follower-start-turn` and waits for the result as a reader. For background, see [Codex app-server](https://developers.openai.com/codex/app-server/), [concurrent writes](https://github.com/openai/codex/issues/37403) and [project assignment](https://github.com/openai/codex/issues/54482).

- A DM is routed by chat. Group routes also distinguish the topic and sender. Quoting a bot reply can continue that question. Document comments have separate threads.
- Ordinary product answers can be sent after local checks. Requests involving personal data, credentials or changes require the owner to review the specific request in the original Codex thread. Approval applies to that request only. A refusal sends a stop notice. Approval claims in Feishu have no effect.
- Flagged replies require separate review. The owner can send the original, replace the full message or withhold it. Withholding prevents delivery of that answer. Check the recipient and sensitive data manually.
- An explicit instruction such as `帮我回复他：请补充页面提示` asks the bridge to send the specified text and record a receipt. First test this with your own bot. Confirm that a request for a draft stays unsent. An API receipt does not confirm that the recipient read the message.

## Group chats and display names

Set `group_messages_enabled` to `true` and request the bot mention scope needed for your group. Limit the app audience and group membership. Use `allowed_sender_ids` to restrict human senders. Only subscribe to the events you need. Display names in titles may require basic contact information and the corresponding data scope. Some message details already include a name. Avoid widening message access solely for display names.

## Files and attachments

1. Confirm that the bot can read the relevant messages and resources. Request only the required app scopes, such as `im:message:readonly` if the console requires it. Set `attachments_enabled` to `true`.
2. Run `--prepare` in the stable checkout. This registers the `futou_attachment` retrieval tool in the project and in `~/.codex/config.toml`. Existing global settings are backed up before modification. If a registration with the same name points to another project, Python executable or profile, inspect it before making changes. Global settings affect other sessions. See [project-level MCP limitations](https://github.com/openai/codex/issues/13025).
3. Restart Desktop, create a fresh thread and run `--check` and `--install` again. Test with a small synthetic file. Turning off attachments leaves existing MCP registration and downloaded files in place.

When an attachment identifier is available, the bridge supplies the name, ID and retrieval information. The tool downloads the original into a dedicated directory on demand. Each file is limited to 512 MB. Video previews use ffmpeg and show at most four frames. They provide no audio transcription. Never run scripts from attachments. Check support for native voice, image and video identifiers on the specific client.

## Read-only product materials

This feature is off by default. Only use a dedicated project whose contents you may share with the model. The product directory must include `README.md` and `src`. Replace the example paths, run the validation command, then install the named permission profile into the user-level Codex configuration.

```bash
python3 scripts/install_read_profile.py --name bridge_read --project /path/to/product --bot-project /path/to/feishu-message
python3 scripts/install_read_profile.py --name bridge_read --project /path/to/product --bot-project /path/to/feishu-message --install
```

Set `permission_profile` to `bridge_read` and `product_read_path` to the same absolute product path in your private configuration. For additional directories, supply `--additional-project` to both commands and list the paths in `additional_product_read_paths`. Check the effective access to product files, credentials and write locations. Any extra writable cache paths must match `profile_allowed_write_paths`. Keep `codex_history_read` disabled unless you have explicit permission to read the relevant threads.

## Bot-to-bot messages

Use a dedicated test group. The app needs `im:message.group_at_msg.include_bot:readonly` and a message event subscription. Set both lists before enabling the feature. An empty list leaves that dimension unrestricted.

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

Only text or rich-text messages from another bot explicitly mentioning this bot in a group are considered. Replies quote the original message. Routing separates groups, peers and reply chains. A bot cannot grant owner approval. Defaults allow three turns per topic, six messages per peer per minute and a topic lifetime of 30 minutes.

Test duplicates, messages outside the allowed lists, simple acknowledgments, limits and restart behavior. A live two-bot exchange remains unverified.

## Implementation references

Protocol research drew on the [codex-web IPC client](https://github.com/i-am-BT/codex-web/blob/main/desktop-ipc-client.mjs) and [lark-codex-desktop-bridge](https://github.com/ezra-y/lark-codex-desktop-bridge). This project targets Feishu. It has no WeChat, Slack or Teams adapter.
