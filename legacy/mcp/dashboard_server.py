"""Loopback-only ChatArchive control UI.

This is an explicitly user-operated frontend over the existing read-only MCP and
CLI. No background sync, login, account automation or arbitrary shell dispatch.
"""
from __future__ import annotations

import hmac
import json
import os
import pathlib
import secrets
import socket
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

PORT = 43872
QCE_PORT = 40653
MCP_PORT = 8988
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/black.css": ("black.css", "text/css; charset=utf-8"),
    "/theme.css": ("theme.css", "text/css; charset=utf-8"),
    "/theme-init.js": ("theme-init.js", "application/javascript; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
}
ALLOWED = {
    "qce", "qq-bridge", "sync", "weport", "weflow",
    "import-qq", "import-wx", "config",
}
PROMPT_NAME = "ChatArchive-Agent-Prompt.generated.md"
PROMPT_HEADER = "<!-- ChatArchive generated agent setup prompt -->"


def build_agent_prompt(root: pathlib.Path) -> str:
    """One portable handoff prompt; absolute paths are resolved on this PC."""
    root = root.resolve()
    executable = root / "bin" / "ChatArchive-MCP.exe"
    stdio = {
        "mcpServers": {
            "chatarchive": {
                "command": str(executable),
                "args": ["--stdio"],
                "env": {"CHATARCHIVE_HOME": str(root)},
            }
        }
    }
    return (
        f"{PROMPT_HEADER}\n"
        "# 帮我接入 ChatArchive\n\n"
        "我已在这台 Windows 电脑安装 ChatArchive，用于查询 QQ 和微信聊天归档。"
        "请按下面步骤完成本机 MCP 接入。\n\n"
        f"安装目录：{root}\n"
        f"使用说明：{root / 'README.md'}\n"
        f"Agent 指引：{root / 'AGENTS.md'}\n\n"
        "1. 检查本机 ChatArchive，读取 AGENTS.md，"
        f"运行 \"{executable}\" --check。\n"
        "2. 在 MCP 配置中添加名为 chatarchive 的本地 stdio 服务。"
        "按你支持的配置格式转换下面的示例：\n\n"
        "```json\n"
        + json.dumps(stdio, ensure_ascii=False, indent=2)
        + "\n```\n\n"
        "3. 也可使用本机 HTTP MCP：http://127.0.0.1:8988/mcp 。\n"
        "4. 重新加载 MCP 工具，调用 archive_status；再用 "
        "list_conversations、read_messages 或 search_messages "
        "进行只读验收。QQ 可以读取已授权 QCE 的消息，"
        "微信查询已导入的本机历史归档。\n"
        "5. 最后只报告：接入状态、可用工具、QQ 群数量、微信归档数量，"
        "以及下一步需要我操作的内容。\n\n"
        "如果你目前无法访问这台电脑或本机 MCP，"
        "直接告诉我需要在哪个 Agent 客户端加载配置。"
        "不要报告未经实际验证的结果。\n"
    )


def save_agent_prompt(root: pathlib.Path) -> tuple[str, pathlib.Path]:
    prompt = build_agent_prompt(root)
    directory = root / "agent"
    directory.mkdir(exist_ok=True)
    path = directory / PROMPT_NAME
    if path.exists() and not path.read_text(encoding="utf-8-sig").startswith(PROMPT_HEADER):
        raise ActionFailed("接入提示词文件已被修改，请先另存。")
    temporary = path.with_name(path.name + ".new")
    if temporary.exists():
        raise ActionFailed("存在未完成的配置文件，请检查 agent 文件夹。")
    temporary.write_text(prompt, encoding="utf-8")
    os.replace(temporary, path)
    return prompt, path


def available(port: int, timeout: float = 0.35) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def _read_count(path: pathlib.Path) -> int | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        return len(value) if isinstance(value, list) else None
    except (OSError, ValueError):
        return None


def current_status(root: pathlib.Path) -> dict:
    qq = root / "exports" / "QQ" / "current"
    wx = root / "exports" / "WeChat"
    return {
        "ok": True,
        "qq_qce_reachable": available(QCE_PORT),
        "wechat_weport_installed": (root / "vendor/wechat/Weport/Weport.exe").is_file(),
        "wechat_weflow_installed": (root / "vendor/wechat/WeFlowCLI/weflow.exe").is_file(),
        "mcp_port_reachable": available(MCP_PORT),
        "qq_groups_indexed": _read_count(qq / "groups.json"),
        "qq_contacts_indexed": _read_count(qq / "friends.json"),
        "wechat_archives_indexed": _read_count(wx / "export_index.json"),
        "agent_prompt_ready": (root / "agent" / PROMPT_NAME).is_file(),
        "source": "local-port-and-file-inspection",
    }


class ActionFailed(Exception):
    pass


class LocalActions:
    def __init__(self, root: pathlib.Path) -> None:
        self.root = root.resolve()

    def _python_cli(self, *args: str) -> list[str]:
        if getattr(sys, "frozen", False):
            return [sys.executable, *args]
        return [sys.executable, str(self.root / "mcp/entry.py"), *args]

    def _run(self, cmd: list[str], timeout: int = 120) -> str:
        env = {**os.environ, "CHATARCHIVE_HOME": str(self.root)}
        completed = subprocess.run(cmd, cwd=str(self.root), env=env, text=True,
                                   encoding="utf-8", errors="replace",
                                   capture_output=True, timeout=timeout)
        if completed.returncode:
            raise ActionFailed("命令执行失败，请检查本机工具连接与授权状态。")
        return completed.stdout.strip()[:2000]

    def _choose_folder(self) -> pathlib.Path | None:
        script = self.root / "app/pick-folder.ps1"
        if not script.is_file():
            raise ActionFailed("本机文件夹选择器缺失。")
        cmd = ["powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy",
               "Bypass", "-File", str(script)]
        result = self._run(cmd, 180).strip()
        if not result or result == "CANCELLED":
            return None
        folder = pathlib.Path(result).resolve()
        if not folder.is_dir():
            raise ActionFailed("未选择有效文件夹。")
        return folder

    def _launch(self, program: str, args: list[str] | None = None,
                *, console: bool = False) -> None:
        path = pathlib.Path(program)
        if not path.is_file():
            raise ActionFailed("所需程序未安装，无法打开。")
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0) if console else 0
        subprocess.Popen([str(path), *(args or [])], cwd=str(path.parent),
                         creationflags=flags, close_fds=True)

    def execute(self, name: str) -> dict:
        if name == "qce":
            if not available(QCE_PORT):
                raise ActionFailed("QCE 没有运行，请先配置 QQ 桥接。")
            webbrowser.open("http://127.0.0.1:40653/qce", new=2)
            return {"ok": True, "message": "已打开 QCE 网页。"}
        if name == "qq-bridge":
            script = self.root / "app/setup-qq.ps1"
            if not script.is_file():
                raise ActionFailed("QQ 配置脚本不存在。")
            flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            subprocess.Popen([
                "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", str(script), "-Root", str(self.root),
            ], cwd=str(self.root), creationflags=flags, close_fds=True)
            return {"ok": True, "message": "已打开 QQ 桥接配置。请按提示操作。"}
        if name == "sync":
            text = self._run(self._python_cli("--sync-qq"), 120)
            return {"ok": True, "message": "QQ 群聊索引同步完成。", "result": text}
        if name == "weport":
            self._launch(str(self.root / "vendor/wechat/Weport/Weport.exe"))
            return {"ok": True, "message": "已打开 Weport。"}
        if name == "weflow":
            exe = self.root / "vendor/wechat/WeFlowCLI/weflow.exe"
            if not exe.is_file():
                raise ActionFailed("WeFlow 不存在。")
            flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            subprocess.Popen(["cmd.exe", "/k", str(exe), "--help"],
                             cwd=str(exe.parent), creationflags=flags, close_fds=True)
            return {"ok": True, "message": "已打开 WeFlow 命令行。"}
        if name in ("import-qq", "import-wx"):
            folder = self._choose_folder()
            if folder is None:
                return {"ok": True, "cancelled": True, "message": "已取消导入。"}
            cli_flag = "--import-qq" if name == "import-qq" else "--import-wechat"
            text = self._run(self._python_cli(cli_flag, str(folder)), 180)
            return {"ok": True, "message": "归档导入完成。", "result": text}
        if name == "config":
            script = self.root / "app/agent-config.ps1"
            if not script.is_file():
                raise ActionFailed("MCP 配置脚本不存在。")
            self._run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                       "-File", str(script), "-Root", str(self.root)], 30)
            prompt, path = save_agent_prompt(self.root)
            return {"ok": True, "message": "接入提示词已生成。", "prompt": prompt,
                    "prompt_file": str(path)}
        raise ActionFailed("不支持的操作。")


class Dashboard(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, address: tuple[str, int], root: pathlib.Path,
                 *, executor=None) -> None:
        if address[0] != "127.0.0.1":
            raise ValueError("Only 127.0.0.1 may be bound")
        self.root = root.resolve()
        self.ui = (pathlib.Path(getattr(sys, "_MEIPASS", self.root)) / "ui").resolve()
        if not (self.ui / "index.html").is_file():
            raise FileNotFoundError("UI files missing from the bundle")
        self.csrf = secrets.token_urlsafe(32)
        self.actions = executor if executor is not None else LocalActions(self.root)
        super().__init__(address, make_handler())


def make_handler():
    class Handler(BaseHTTPRequestHandler):
        server: Dashboard
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args) -> None:
            # No request body, token, user archive or content in logs.
            pass

        def _headers(self, content_type: str, size: int) -> None:
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(size))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; script-src 'self'; style-src 'self'; "
                             "connect-src 'self'; img-src 'self' data:; "
                             "object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()

        def _send(self, status: int, data: dict) -> None:
            raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self._headers("application/json; charset=utf-8", len(raw))
            self.wfile.write(raw)

        def _host_ok(self) -> bool:
            # Prevent DNS rebinding from tricking a remote origin into
            # claiming the local CSRF token under an attacker-owned host.
            expected = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host") != expected:
                self._send(421, {"ok": False, "error": "Invalid local host"})
                return False
            return True

        def do_GET(self) -> None:
            if not self._host_ok():
                return
            route = urlparse(self.path).path
            if route == "/api/status":
                self._send(200, current_status(self.server.root))
                return
            if route == "/api/session":
                self._send(200, {"ok": True, "token": self.server.csrf})
                return
            if route == "/api/agent-prompt":
                target = self.server.root / "agent" / PROMPT_NAME
                if not target.is_file():
                    self._send(404, {"ok": False, "error": "尚未生成接入提示词"})
                    return
                raw = target.read_text(encoding="utf-8-sig")
                if not raw.startswith(PROMPT_HEADER):
                    self._send(409, {"ok": False, "error": "接入提示词已被修改"})
                    return
                self._send(200, {"ok": True, "prompt": raw})
                return
            info = STATIC.get(route)
            if info is None:
                self._send(404, {"ok": False, "error": "Not found"})
                return
            name, mime = info
            data = (self.server.ui / name).read_bytes()
            self.send_response(200)
            self._headers(mime, len(data))
            self.wfile.write(data)

        def do_POST(self) -> None:
            if not self._host_ok():
                return
            if urlparse(self.path).path != "/api/action":
                self._send(404, {"ok": False, "error": "Not found"})
                return
            origin = self.headers.get("Origin", "")
            expected = f"http://127.0.0.1:{self.server.server_port}"
            if origin and origin != expected:
                self._send(403, {"ok": False, "error": "Invalid origin"})
                return
            token = self.headers.get("X-ChatArchive-Token", "")
            if not token or not hmac.compare_digest(token, self.server.csrf):
                self._send(403, {"ok": False, "error": "Invalid session token"})
                return
            if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
                self._send(415, {"ok": False, "error": "JSON required"})
                return
            try:
                size = int(self.headers.get("Content-Length", "-1"))
            except ValueError:
                size = -1
            if size < 2 or size > 2048:
                self._send(413, {"ok": False, "error": "Request size invalid"})
                return
            try:
                obj = json.loads(self.rfile.read(size))
            except (ValueError, UnicodeDecodeError):
                self._send(400, {"ok": False, "error": "Invalid JSON"})
                return
            name = obj.get("name") if isinstance(obj, dict) else None
            if name not in ALLOWED:
                self._send(400, {"ok": False, "error": "Unsupported action"})
                return
            try:
                result = self.server.actions.execute(name)
                self._send(200, result)
            except ActionFailed as exc:
                # A normal actionable user error (e.g., QCE is not running)
                # is an application result, not a broken network request.
                # Return JSON so the UI can show its concise explanation
                # without noisy browser-console HTTP failures.
                self._send(200, {"ok": False, "error": str(exc)[:300]})
            except subprocess.TimeoutExpired:
                self._send(200, {"ok": False, "error": "操作超时，请检查本机工具状态。"})
            except Exception:
                # No private process error/output paths in the response.
                self._send(500, {"ok": False, "error": "操作失败，请在本机查看工具状态。"})

    return Handler


def run(root: pathlib.Path, port: int = PORT) -> None:
    server = Dashboard(("127.0.0.1", port), root)
    print(f"CHATARCHIVE_UI_READY http://127.0.0.1:{port}/", flush=True)
    try:
        server.serve_forever(poll_interval=0.25)
    finally:
        server.server_close()
