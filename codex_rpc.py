"""Synchronous JSONL transport for a private, short-lived Codex app-server."""
from __future__ import annotations

import json
import os
import selectors
import subprocess
import time
import uuid
from contextlib import contextmanager
from pathlib import Path


class Connection:
    def __init__(self, process: subprocess.Popen):
        self.process = process
        self.buffer = bytearray()
        self.sequence = 0

    def send(self, message: dict) -> None:
        stream = self.process.stdin
        stream.write((json.dumps(message, ensure_ascii=False) + "\n").encode())
        stream.flush()

    def receive(self, deadline: float) -> dict:
        # TextIOWrapper.readline can prefetch a second line invisible to select().
        with selectors.DefaultSelector() as selector:
            selector.register(self.process.stdout, selectors.EVENT_READ)
            while time.monotonic() < deadline:
                end = self.buffer.find(b"\n")
                if end >= 0:
                    line = self.buffer[:end]
                    del self.buffer[:end + 1]
                    frame = json.loads(line)
                    if not isinstance(frame, dict):
                        raise RuntimeError("Invalid app-server message")
                    return frame
                if not selector.select(max(0, deadline - time.monotonic())):
                    break
                chunk = os.read(self.process.stdout.fileno(), 65536)
                if not chunk:
                    raise RuntimeError("Codex app-server closed unexpectedly")
                self.buffer.extend(chunk)
        raise TimeoutError("Codex app-server did not respond")

    def call(self, method: str, params: dict, timeout: float = 20) -> dict:
        self.sequence += 1
        self.send({"id": self.sequence, "method": method, "params": params})
        deadline = time.monotonic() + timeout
        while True:
            frame = self.receive(deadline)
            if "method" in frame:
                if "id" in frame:
                    raise RuntimeError("Unexpected app-server request; no approval granted")
                continue
            if frame.get("id") == self.sequence:
                if "error" in frame:
                    raise RuntimeError(f"Codex {method} failed (code {frame['error'].get('code')})")
                return frame.get("result") or {}


@contextmanager
def _server(project: Path, *, text_only: bool, disable_mcp: tuple[str, ...] = ()):
    command = ["codex", "app-server", "--listen", "stdio://"]
    if text_only:
        for feature in ("apps", "plugins", "shell_tool", "hooks", "memories", "browser_use"):
            command.extend(["--disable", feature])
        command.extend(["-c", 'web_search="disabled"', "--disable", "skill_mcp_dependency_install"])
        if disable_mcp:
            # Empty tables merge with user settings. Explicitly override every active entry.
            names = [json.dumps(name, ensure_ascii=False) + "={enabled=false}" for name in disable_mcp]
            command.extend(["-c", "mcp_servers={" + ",".join(names) + "}"])
    with subprocess.Popen(command, cwd=project,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as process:
        try:
            rpc = Connection(process)
            rpc.call("initialize", {"clientInfo": {
                "name": "feishu_codex_bridge", "title": "Feishu Codex Bridge", "version": "0.4.1"},
                "capabilities": {"experimentalApi": True}})
            rpc.send({"method": "initialized", "params": {}})
            yield rpc
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def _active_mcp(rpc: Connection, project: Path) -> tuple[str, ...]:
    config = rpc.call("config/read", {"includeLayers": False, "cwd": str(project)}).get("config")
    if not isinstance(config, dict):
        raise RuntimeError("Cannot verify Codex MCP configuration")
    servers = config.get("mcp_servers", {})
    if not isinstance(servers, dict) or any(not isinstance(s, dict) for s in servers.values()):
        raise RuntimeError("Unexpected Codex MCP configuration")
    return tuple(name for name, server in servers.items() if server.get("enabled") is not False)


@contextmanager
def connect(project: Path, *, text_only: bool = False):
    """Check effective settings before a text session sees any user input."""
    with _server(project, text_only=text_only) as rpc:
        active = _active_mcp(rpc, project) if text_only else ()
        if not active:
            yield rpc
            return
    with _server(project, text_only=True, disable_mcp=active) as rpc:
        if _active_mcp(rpc, project):
            raise RuntimeError("Cannot disable configured MCP servers for text mode")
        yield rpc


def project_id(rpc: Connection, root: Path, *, create: bool = False) -> str:
    """Do not change existing project roots or silently resolve ambiguity."""
    matches = []
    cursor = None
    while True:
        page = rpc.call("project/list", {"limit": 100, "cursor": cursor})
        for project in page["data"]:
            if any(item.get("path") == str(root) for item in project["roots"]):
                matches.append(project["id"])
        cursor = page.get("nextCursor")
        if not cursor:
            break
    if not matches and create:
        rpc.call("project/create", {
            "idempotencyKey": str(uuid.uuid5(uuid.NAMESPACE_URL, root.as_uri())),
            "name": root.name, "roots": [{"path": str(root)}]})
        return project_id(rpc, root)
    if len(matches) != 1:
        raise RuntimeError(f"Codex 项目精确匹配数量为 {len(matches)}，请在桌面版核对项目根目录")
    return matches[0]
