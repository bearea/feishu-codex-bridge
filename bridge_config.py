"""Shared public configuration validation, with explicit legacy defaults."""
from __future__ import annotations

import re
from pathlib import Path

from bot_channel import BotPolicy


def backend(data: dict) -> str:
    mode = data.get("backend", "desktop")
    if mode not in ("app-server", "desktop"):
        raise ValueError("backend must be app-server or desktop")
    return mode


def attachments_enabled(data: dict) -> bool:
    return data.get("attachments_enabled", backend(data) == "desktop")


def groups_enabled(data: dict) -> bool:
    return data.get("group_messages_enabled", backend(data) == "desktop")


def validate(data: dict) -> None:
    mode = backend(data)
    BotPolicy.from_config(data)
    for key in ("attachments_enabled", "group_messages_enabled", "comment_events_enabled",
                "codex_history_read", "comment_read_body"):
        if key in data and not isinstance(data[key], bool):
            raise ValueError(f"{key} must be a boolean")
    for key in ("project_dir", "lark_profile", "launchd_label"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", data["launchd_label"]):
        raise ValueError("invalid launchd_label")
    for key in ("model", "event_cli", "bot_display_name", "permission_profile",
                "product_read_path", "reasoning_effort", "codex_bundle_id"):
        if key in data and not isinstance(data[key], str):
            raise ValueError(f"{key} must be a string")
    if not data.get("event_cli", "lark-cli").strip():
        raise ValueError("event_cli cannot be empty")
    ids = data.get("allowed_sender_ids", [])
    if not isinstance(ids, list) or not all(isinstance(v, str) and
                                            re.fullmatch(r"ou_[A-Za-z0-9_-]+", v) for v in ids):
        raise ValueError("allowed_sender_ids must be a list of Feishu user open_ids")
    for key in ("profile_allowed_write_paths", "additional_product_read_paths"):
        paths = data.get(key, [])
        if not isinstance(paths, list) or any(not isinstance(p, str) or not Path(p).is_absolute()
                                              for p in paths):
            raise ValueError(f"{key} must be a list of absolute paths")
    if mode == "app-server" and (attachments_enabled(data) or groups_enabled(data) or any(
            data.get(k) for k in ("permission_profile", "product_read_path", "codex_history_read",
                                  "bot_messages_enabled", "additional_product_read_paths",
                                  "profile_allowed_write_paths"))):
        raise ValueError("app-server 不支持群聊、附件、机器人互聊、自定义权限、项目资料或跨会话读取")
