**English** · [简体中文](verification.md)

# What we tested

[Home](../README.md) · [Setup](setup.en.md) · [English replay](media/feishu-codex-en.mp4) · [Original recording](media/feishu-codex.mp4)

On December 28, 2026 (Beijing time), the app owner tested a direct chat with their own Feishu bot using an existing app on one Mac. The test used a separate checkout, project and LaunchAgent label. The sender list allowed only the owner.

## Versions

The real Feishu exchange, follow-ups and restart checks used the 0.4.0 preview. Version 0.4.1 changed the repository name, default installation source and client version. We verified the renamed repository, installation URLs and existing plugin ID. A clean plugin install from `main`, repeat installation, upgrade from a 0.3.0 source using the old URL and uninstall were tested separately in an isolated Codex directory.

## Results

| Check | Observed result |
| --- | --- |
| Baseline | All 116 original tests passed. The old service was unloaded. Its attachment and permission prerequisites were unmet. The Desktop socket existed but refused a connection. |
| New installation | Tested preparation, repeat runs and protection against a profile change using an empty checkout and temporary home. Registering the same project twice left exactly one match. The original service and private configuration were preserved. |
| Text mode | Installed an independent LaunchAgent. Verified `/ping`, a product question, a follow-up in the same thread and both Feishu replies. Confirmed both turns separately through the Desktop history interface. |
| Reset and restart | After `/new`, the next question used a different thread and both original turns remained. After a service restart, Codex remembered that a cart contained zero items. The follow-up, `/ping` and `/help` all received replies. |
| Duplicates and safety | A repeated message ID plus a follow-up yielded two turns in real Codex. A simulated restart request received a read-only notice with no action. Regression coverage includes credentials, sender limits, stale retries, invalid approvals and unsupported tools. |
| Tool isolation | The active custom MCP server count was one before the test, zero in the text process and one afterward. A simulated configuration that could not be disabled prevented submission. |
| Final Feishu check | With official Feishu CLI 1.0.102, all 17 checks passed. Tested `/ping`, `/new` with a question and a follow-up. Codex calculated a 15:30 cancellation deadline for payment at 15:10 plus 20 minutes. The project history matched the delivered replies. The test service was removed. |
| English example | Sent the two English README questions directly through the read-only Codex text backend. Both turns appeared in one project thread. The replies gave 14:25 and correctly treated payment at 14:24 as on time. One earlier run answered in Chinese. This check did not send new Feishu messages. |
| Automated checks | The preview passed 143 tests each on macOS with Python 3.11, 3.12 and 3.15. Later checks also cover the renamed installation source and language links. The test suite uses synthetic data and runs without Feishu or Codex credentials. |

## Recording and reproduction

The test Mac ran macOS 26.3.2 on Apple Silicon, Codex CLI 0.173.0 and Node.js 24.15.0. The first DM used Feishu CLI 1.0.96, with a separate official 1.0.102 event binary for the reload. Use the same compatible official CLI for both messages and events. The recording used the account’s default model with low reasoning effort.

Follow the [verification steps](setup.en.md#start-and-verify) with the fictional order rule on the homepage. For the original recording, we checked that both turns belonged to one Codex project and thread and compared the final answers with the messages read back from Feishu. The recording view contains only the questions and answers. It omits native windows, names, paths and session IDs.

The English GIF and MP4 replay a translation of that Chinese exchange. The separate English backend check above is independent of the recording. Waiting time is compressed, so the clip cannot measure response latency.

## Limits

- **Document comments** — The IM and comment listeners were ready together on CLI 1.0.102. Simulated events covered comment-only access, paused deliveries, separate threads and replies. The CLI accepted the reply parameters in a dry run. Reading a historical test comment returned `1069301`. No new comment was written to a live document. End-to-end comment delivery is unverified.
- **Desktop mode** — Desktop build `26.1218.51550` (`com.openai.codex`) rejected the handshake. The setup check detected this before installation. Protocol and regression tests cover writes, approvals, attachments and manual replies. They do not establish compatibility with that build.
- **Other environments** — A fresh Mac and tenant, other employees, international Lark, groups, multiple bots and large attachments still need live tests. See [how to contribute a redacted report](../CONTRIBUTING.md).
