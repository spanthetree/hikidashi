"""CLI: hikidashi mcp [--server URL]

The library for an AI assistant that starts its MCP servers itself, over stdin
and stdout. It passes each message to a running Hikidashi's /mcp and prints the
answer, so the server decides whose library it is: with accounts on, put an API
token with read:library in HIKIDASHI_API_TOKEN.

A client that can call a URL needs none of this: give it the server's /mcp.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Iterable
from typing import Any, TextIO

from app.config import settings

VERSION_KEY = "io.modelcontextprotocol/protocolVersion"  # in _meta, since 2026-07-28
FAILED = -32000  # JSON-RPC's first code for a server's own errors
TIMEOUT = 120  # a first search loads the embedding model


def _header(value: str) -> str:
    """As the protocol sends what a header cannot hold."""
    if value.isascii() and value.isprintable() and value == value.strip():
        return value
    return f"=?base64?{base64.b64encode(value.encode()).decode()}?="


class Bridge:
    def __init__(self, server: str, token: str | None):
        self.url = server.rstrip("/") + "/mcp"
        self.token = token
        self.version: str | None = None  # as `initialize` settled it

    def _request(self, line: str, msg: dict[str, Any]) -> urllib.request.Request:
        raw = msg.get("params")
        params: dict[str, Any] = raw if isinstance(raw, dict) else {}
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "hikidashi-mcp",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        # Over HTTP the message's version, method and target are headers too.
        meta = params.get("_meta")
        version = (meta.get(VERSION_KEY) if isinstance(meta, dict) else None) or self.version
        if version:
            headers["MCP-Protocol-Version"] = _header(str(version))
        if msg.get("method"):
            headers["Mcp-Method"] = _header(str(msg["method"]))
        if name := params.get("name") or params.get("uri"):
            headers["Mcp-Name"] = _header(str(name))
        return urllib.request.Request(self.url, data=line.encode(), headers=headers)

    def answer(self, line: str) -> dict[str, Any] | None:
        """The server's reply to one message; None for a notification's."""
        try:
            msg = json.loads(line)
        except ValueError:
            return _error(None, -32700, "That line is not JSON.")
        if not isinstance(msg, dict):
            return _error(None, -32600, "One JSON-RPC message a line, as an object.")
        try:
            with urllib.request.urlopen(self._request(line, msg), timeout=TIMEOUT) as r:
                body = r.read()
            reply = json.loads(body) if body else None
        except urllib.error.HTTPError as exc:
            reply = self._refused(exc, msg)
        except (OSError, ValueError) as exc:
            why = getattr(exc, "reason", exc)
            reply = _error(msg.get("id"), FAILED, f"No answer from Hikidashi at {self.url}: {why}")
        if msg.get("method") == "initialize" and isinstance(reply, dict):
            self.version = (reply.get("result") or {}).get("protocolVersion")
        return reply if "id" in msg else None

    def _refused(self, exc: urllib.error.HTTPError, msg: dict[str, Any]) -> dict[str, Any]:
        try:
            body = json.load(exc)
        except ValueError:
            body = None
        if isinstance(body, dict) and "jsonrpc" in body:
            return {**body, "id": msg.get("id")}
        detail = body.get("detail") if isinstance(body, dict) else None
        text = f"{exc.code}: {detail or exc.reason}"
        if exc.code == 401:
            text += (
                " Put an API token with read:library in HIKIDASHI_API_TOKEN: make one on "
                "Your account, or with `hikidashi token make`."
            )
        return _error(msg.get("id"), FAILED, text)


def _error(msg_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


def serve(bridge: Bridge, lines: Iterable[str], out: TextIO) -> None:
    # shortcut: one message at a time; threads if a client's calls ever queue.
    for line in lines:
        if line.strip() and (reply := bridge.answer(line)) is not None:
            print(json.dumps(reply), file=out, flush=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="hikidashi mcp",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument(
        "--server",
        default=settings.server or f"http://localhost:{settings.port}",
        help="the Hikidashi to ask (default HIKIDASHI_SERVER, else this machine's: %(default)s)",
    )
    args = ap.parse_args(argv)
    try:
        serve(Bridge(args.server, os.environ.get("HIKIDASHI_API_TOKEN")), sys.stdin, sys.stdout)
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
