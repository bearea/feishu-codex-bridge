#!/usr/bin/env python3
"""Prepare, validate, install, and uninstall the macOS LaunchAgent."""

from __future__ import annotations

import argparse
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from bot_channel import own_bot_id
from codex_rpc import connect, project_id
from bridge_config import attachments_enabled, backend, validate
from desktop_ipc import DesktopIpc

EXAMPLE = ROOT / "config.example.json"
ATTACHMENT_TOOL = "fetch_feishu_attachment"


def attachment_mcp_spec(project: Path, profile: str) -> dict:
    return {
        "command": shutil.which("python3") or sys.executable,
        "args": [str(ROOT / "attachment_mcp.py")],
        "enabled_tools": [ATTACHMENT_TOOL],
        "default_tools_approval_mode": "approve",
        "tool_timeout_sec": 200,
        "env": {"FEISHU_CODEX_PROJECT_DIR": str(project),
                "FEISHU_CODEX_LARK_PROFILE": profile},
    }


def attachment_mcp_toml(project: Path, profile: str) -> str:
    spec = attachment_mcp_spec(project, profile)
    return (
        "[mcp_servers.futou_attachment]\n"
        f"command = {json.dumps(spec['command'])}\n"
        f"args = [{json.dumps(spec['args'][0])}]\n"
        f"enabled_tools = [{json.dumps(ATTACHMENT_TOOL)}]\n"
        "default_tools_approval_mode = \"approve\"\n"
        "tool_timeout_sec = 200\n"
        "\n[mcp_servers.futou_attachment.env]\n"
        f"FEISHU_CODEX_PROJECT_DIR = {json.dumps(str(project))}\n"
        f"FEISHU_CODEX_LARK_PROFILE = {json.dumps(profile)}\n"
    )


def ensure_global_attachment_mcp(project: Path, profile: str) -> None:
    """Desktop may ignore project MCP config; add one validated user-level entry."""
    path = Path.home() / ".codex" / "config.toml"
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.exists():
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
                       "w", encoding="utf-8") as stream:
            stream.write(attachment_mcp_toml(project, profile))
        return
    source = path.read_text(encoding="utf-8")
    current = tomllib.loads(source).get("mcp_servers", {}).get("futou_attachment")
    expected = attachment_mcp_spec(project, profile)
    if current == expected:
        return
    if current is not None:
        raise RuntimeError("全局 futou_attachment 配置与当前项目不同；请先检查 ~/.codex/config.toml")
    updated = source.rstrip() + "\n\n" + attachment_mcp_toml(project, profile)
    assert tomllib.loads(updated)["mcp_servers"]["futou_attachment"] == expected
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False,
                                     prefix=f"config.toml.before-futou-attachment-{stamp}-") as backup:
        backup.write(source)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix="config.toml.futou-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(updated)
        if path.read_text(encoding="utf-8") != source:
            raise RuntimeError("Codex 配置在安装过程中发生变化，已保留现有配置，请重试")
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
    print(f"已登记 Codex Desktop 取件工具；原配置备份：{backup.name}")


def config_path(raw: str | None) -> Path:
    return Path(raw or os.environ.get("FEISHU_CODEX_CONFIG") or ROOT / "config.json").expanduser().resolve()


def load_config(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("config must be a JSON object")
    return data


def project_path(data: dict) -> Path:
    raw = str(data.get("project_dir") or "./feishu-message")
    path = Path(raw).expanduser()
    return (path if path.is_absolute() else ROOT / path).resolve()


def prepare(path: Path, profile: str | None = None) -> None:
    if not path.exists():
        template = load_config(EXAMPLE)
        if profile is not None:
            template["lark_profile"] = profile
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w",
                       encoding="utf-8") as stream:
            json.dump(template, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        print(f"已生成配置模板：{path}")
    data = load_config(path)
    validate(data)
    if profile is not None and data.get("lark_profile") != profile:
        raise RuntimeError("已有配置使用其他 profile，请先检查配置；未覆盖已有文件")
    project = project_path(data)
    project.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = project / "AGENTS.md"
    if not target.exists():
        shutil.copy2(ROOT / "project" / "AGENTS.md", target)
    if attachments_enabled(data):
        profile = str(data.get("lark_profile") or "futou_bot")
        mcp_config = project / ".codex" / "config.toml"
        if not mcp_config.exists():
            mcp_config.parent.mkdir(parents=True, exist_ok=True)
            mcp_config.write_text(attachment_mcp_toml(project, profile), encoding="utf-8")
        ensure_global_attachment_mcp(project, profile)
    print(f"Codex 项目目录：{project}")
    print("运行 python3 scripts/setup.py --register-project 或在桌面版添加此项目。")


def check_registered_project(project: Path, *, create: bool = False) -> None:
    with connect(project) as rpc:
        project_id(rpc, project, create=create)


def register_project(path: Path) -> None:
    data = load_config(path)
    validate(data)
    project = project_path(data)
    if not (project / "AGENTS.md").is_file():
        raise RuntimeError("找不到已准备的项目，请先运行 --prepare")
    check_registered_project(project, create=True)
    print("已确认项目归属，没有创建对话。")


def check_mcp(project: Path, profile: str) -> None:
    expected = attachment_mcp_spec(project, profile)
    for base in (project, Path.home()):
        config = base / ".codex" / "config.toml"
        entry = tomllib.loads(config.read_text(encoding="utf-8")).get(
            "mcp_servers", {}).get("futou_attachment")
        if entry != expected:
            raise RuntimeError("取件工具配置不一致")


def check_permissions(data: dict) -> None:
    profile = data.get("permission_profile")
    root = data.get("product_read_path")
    extra = data.get("additional_product_read_paths", [])
    if not profile:
        if root or extra or data.get("profile_allowed_write_paths"):
            raise ValueError("需要明确的 permission_profile")
        return
    permissions = tomllib.loads((Path.home() / ".codex" / "config.toml").read_text())
    if profile not in permissions.get("permissions", {}):
        raise RuntimeError("未知的权限配置")
    if not root or not Path(root).is_absolute() or not Path(root).is_dir():
        raise ValueError("需要现有的绝对路径")
    if any(not (Path(path) / "src").is_dir() for path in extra):
        raise ValueError("额外项目缺少 src")


def check_event(executable: str, event: str) -> None:
    result = subprocess.run([executable, "event", "schema", event, "--json"],
                            capture_output=True, text=True, timeout=15, check=True)
    schema = json.loads(result.stdout)
    if not isinstance(schema, dict) or schema.get("key") != event or "bot" not in schema.get("auth_types", []):
        raise ValueError("缺少事件定义")


def check_text_mode(project: Path) -> None:
    with connect(project, text_only=True):
        pass


def check_account(project: Path) -> None:
    with connect(project) as rpc:
        status = rpc.call("account/read", {"refreshToken": False})
        if not status.get("account") and status.get("requiresOpenaiAuth") is not False:
            raise RuntimeError("Codex 未登录")


def active_events(cli: str, profile: str) -> set[str]:
    proc = subprocess.run([cli, "--profile", profile, "event", "status", "--current", "--json"],
                          capture_output=True, text=True, timeout=10, check=True)
    apps = json.loads(proc.stdout).get("apps") or []
    return {entry["event_key"] for app in apps if app.get("running") is True
            for entry in app.get("consumers") or []}


def inspect_installation(path: Path, *, runtime: bool = False) -> tuple[dict, dict, dict]:
    """Never include subprocess output, raw exceptions, paths or account IDs in a report."""
    rows = []
    paths = {name: shutil.which(name) or "" for name in ("codex", "lark-cli", "node")}

    def result(key: str, success: bool, hint: str, *, optional: bool = False) -> None:
        rows.append({"id": key, "status": "ok" if success else "warn" if optional else "fail",
                     "hint": "" if success else hint})

    def probe(key, action, hint, *, optional=False):
        try:
            action()
        except (OSError, ValueError, RuntimeError, TypeError, AttributeError, KeyError,
                subprocess.SubprocessError, plistlib.InvalidFileException):
            result(key, False, hint, optional=optional)
            return False
        result(key, True, hint)
        return True

    def report():
        return {"ok": not any(row["status"] == "fail" for row in rows), "checks": rows}

    result("macOS", sys.platform == "darwin", "请在 macOS 登录会话中运行")
    for name, executable in paths.items():
        result(name, bool(executable), f"安装 {name}，确认终端能找到该命令")
    try:
        data = load_config(path)
        validate(data)
    except (OSError, ValueError) as exc:
        hint = ("先执行 python3 scripts/setup.py --prepare" if not path.exists()
                else "检查配置文件格式及必填字段")
        if type(exc) is ValueError and not isinstance(exc, UnicodeError):
            hint = str(exc)
        result("config", False, hint)
        return report(), {}, paths
    result("config", True, "")
    project = project_path(data)
    profile = data["lark_profile"]
    prepared = project.is_dir() and (project / "AGENTS.md").is_file()
    result("workspace", prepared, "先运行 --prepare，保留项目中的 AGENTS.md")
    if attachments_enabled(data):
        probe("attachments", lambda: check_mcp(project, profile),
              "检查两处 futou_attachment 的目录与 profile，再运行 --prepare")
    if backend(data) == "desktop":
        def handshake():
            with DesktopIpc(timeout=3):
                pass
        probe("desktop-ipc", handshake,
              "打开并登录支持 IPC 的桌面版；若握手仍失败，参照指南使用独立的 app-server 配置")
    probe("permissions", lambda: check_permissions(data),
          "检查 permission_profile、产品目录和额外读取范围")
    if prepared and paths["codex"]:
        if backend(data) == "app-server":
            probe("text-mode", lambda: check_text_mode(project),
                  "检查 Codex CLI 是否支持文字模式参数，以及本机 MCP 能否逐项禁用")
        probe("codex-account", lambda: check_account(project),
              "请运行 codex login 并确认 app-server 可用")
        probe("project", lambda: check_registered_project(project),
              "检查 Codex 登录和项目归属，先用 --register-project 登记专属目录")
    if paths["lark-cli"]:
        probe("bot", lambda: own_bot_id(profile),
              "用 lark-cli --profile <名称> auth status --json --verify 核对 bot 身份")
    cli = data.get("event_cli", "lark-cli")
    probe("im-event", lambda: check_event(cli, "im.message.receive_v1"),
          "检查 event_cli，确认支持 im.message.receive_v1")
    if data.get("comment_events_enabled"):
        probe("comment-event", lambda: check_event(cli, "drive.notice.comment_add_v1"),
              "运行 lark-cli update 并检查 event_cli，需支持 drive.notice.comment_add_v1")
    if runtime:
        def service():
            label = data["launchd_label"]
            verify_owned_plist(plist_path(label), label)
            proc = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{label}"],
                                  text=True, capture_output=True, timeout=5, check=True)
            if not re.search(r"(?m)^\s*state = running$", proc.stdout):
                raise RuntimeError("未在运行")
        probe("service", service, "服务不在此目录运行；首次安装前正常，检查通过后用 --install", optional=True)
        events = set()
        if probe("event-status", lambda: events.update(active_events(cli, profile)),
                 "使用 lark-cli event status --current 检查此应用的连接", optional=True):
            result("im-listener", "im.message.receive_v1" in events,
                   "未检测到私聊监听；安装后检查后台日志和订阅", optional=True)
            if data.get("comment_events_enabled"):
                result("comment-listener", "drive.notice.comment_add_v1" in events,
                       "未检测到评论监听；检查应用权限和订阅", optional=True)
    return report(), data, paths


def print_report(report: dict) -> None:
    labels = {"fail": "失败", "warn": "提示", "ok": "通过"}
    for row in report["checks"]:
        print(f"[{labels[row['status']]}] {row['id']}  {row['hint']}".rstrip())
    if report["ok"]:
        print("安装前置检查通过。订阅、发布和问答仍需在机器人私聊中验收。")


def check(path: Path) -> tuple[dict, Path, dict[str, str]]:
    report, data, paths = inspect_installation(path)
    print_report(report)
    if not report["ok"]:
        raise RuntimeError("前置检查未通过，请按上方提示修复")
    return data, project_path(data), paths


def plist_path(label: str) -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{label}.plist"


def verify_owned_plist(path: Path, label: str) -> None:
    """Refuse to modify a LaunchAgent that does not belong to this checkout."""
    with path.open("rb") as stream:
        plist = plistlib.load(stream)
    args = plist.get("ProgramArguments") or []
    expected_program = (ROOT / "bridge.py").resolve()
    if (plist.get("Label") != label or len(args) < 2 or
            Path(args[1]).resolve() != expected_program or
            Path(plist.get("WorkingDirectory") or "/").resolve() != ROOT.resolve()):
        raise RuntimeError(f"LaunchAgent 不属于当前桥接目录，已停止操作：{path}")


def build_plist(data: dict, paths: dict[str, str], config: Path, logs: Path) -> dict:
    python_path = shutil.which("python3") or sys.executable
    binary_dirs = [str(Path(python_path).parent)]
    for value in paths.values():
        binary_dirs.extend((str(Path(value).parent), str(Path(value).resolve().parent)))
    binary_dirs += ["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"]
    env = {"PATH": ":".join(dict.fromkeys(binary_dirs)),
           "FEISHU_CODEX_CONFIG": str(config)}
    return {"Label": str(data["launchd_label"]),
             "ProgramArguments": [python_path, str(ROOT / "bridge.py")],
             "WorkingDirectory": str(ROOT), "EnvironmentVariables": env,
             "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 10,
             "StandardOutPath": str(logs / "bridge.stdout.log"),
             "StandardErrorPath": str(logs / "bridge.stderr.log")}


def install(path: Path) -> None:
    data, _project, paths = check(path)
    label = str(data["launchd_label"])
    logs = ROOT / "logs"
    logs.mkdir(mode=0o700, exist_ok=True)
    path_to_plist = plist_path(label)
    path_to_plist.parent.mkdir(parents=True, exist_ok=True)
    plist = build_plist(data, paths, path, logs)
    if path_to_plist.exists():
        verify_owned_plist(path_to_plist, label)
        subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}", str(path_to_plist)],
                       capture_output=True, text=True, check=False)
    with path_to_plist.open("wb") as stream:
        plistlib.dump(plist, stream)
    path_to_plist.chmod(0o644)
    subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(path_to_plist)],
                   check=True)
    print(f"已安装并启动：{label}")
    print(f"运行日志：{logs / 'bridge.stderr.log'}")


def uninstall(path: Path) -> None:
    data = load_config(path)
    label = str(data.get("launchd_label") or "")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", label):
        raise RuntimeError("launchd_label 无效，无法确定要卸载的服务")
    path_to_plist = plist_path(label)
    if not path_to_plist.exists():
        print(f"服务未安装：{label}")
        return
    verify_owned_plist(path_to_plist, label)
    domain_label = f"gui/{os.getuid()}/{label}"
    active = subprocess.run(["launchctl", "print", domain_label],
                            capture_output=True, text=True, check=False)
    if active.returncode == 0:
        subprocess.run(["launchctl", "bootout", domain_label], check=True)
    path_to_plist.unlink()
    print(f"已停止并卸载桥接服务：{label}")
    print("本地配置、问答记录和日志已保留。")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prepare", action="store_true", help="生成配置和 Codex 项目目录")
    group.add_argument("--check", action="store_true", help="检查本机配置但不安装服务")
    group.add_argument("--register-project", action="store_true", help="登记或复用本地 Codex 项目")
    group.add_argument("--doctor", action="store_true", help="汇总检查、故障提示及服务状态")
    parser.add_argument("--json", action="store_true", help="输出脱敏的 --doctor JSON 报告")
    group.add_argument("--install", action="store_true", help="安装并启动 LaunchAgent")
    group.add_argument("--uninstall", action="store_true", help="停止并卸载 LaunchAgent，保留本地数据")
    parser.add_argument("--profile", help="首次 --prepare 时指定飞书 CLI profile")
    parser.add_argument("--config", help="配置文件路径，默认仓库根目录 config.json")
    args = parser.parse_args()
    if args.json and not args.doctor:
        parser.error("--json 仅用于 --doctor")
    if args.profile is not None and (not args.prepare or not args.profile.strip()):
        parser.error("--profile 只能与 --prepare 一起使用，且不能为空")
    path = config_path(args.config)
    try:
        if args.prepare:
            prepare(path, args.profile)
        elif args.register_project:
            register_project(path)
        elif args.doctor:
            report, _, _ = inspect_installation(path, runtime=True)
            if args.json:
                print(json.dumps(report, ensure_ascii=False))
            else:
                print_report(report)
            if not report["ok"]:
                parser.exit(1)
        elif args.check:
            check(path)
        elif args.uninstall:
            uninstall(path)
        else:
            install(path)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"配置失败：{exc}\n")


if __name__ == "__main__":
    main()
