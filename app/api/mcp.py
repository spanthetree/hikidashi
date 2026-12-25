"""POST /mcp: the library for AI assistants, over MCP (#54, ADR 0024).

Who is asking is settled here, by the app's own sign-in and token rules; the
official SDK then speaks the protocol, both the versions with a handshake and
the stateless one after. Nothing is kept between requests: each carries its
token and gets one JSON answer.

app/api/mcp_tools.py has the tools, and is imported with the SDK on the first
request: they cost 36 MB, and most servers never use them.
"""

from __future__ import annotations

import importlib
import importlib.util
from collections.abc import Callable
from typing import TYPE_CHECKING

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import Response

from app.accounts import User

if TYPE_CHECKING:
    from starlette.types import Receive, Scope, Send


class _Handoff(Response):
    """The SDK's answer to this request."""

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        from app.api.mcp_tools import manager

        # A manager runs once, so each request has its own: there is no session
        # to keep, and nothing to start and stop with the app.
        one = manager()
        async with one.run():
            await one.handle_request(scope, receive, send)


def install(app: FastAPI, reader: Callable[..., User]) -> None:
    """Serve /mcp to whoever `reader`, a dependency, lets read a library."""

    def ready(request: Request, user: User = Depends(reader)) -> None:
        # Not async, so that the first import is off the event loop.
        request.state.mcp_user = user
        if not importlib.util.find_spec("mcp"):
            raise HTTPException(501, "The MCP endpoint needs Python 3.12 or 3.13 on the server.")
        importlib.import_module("app.api.mcp_tools")

    # GET and DELETE are for sessions, which there are none of: the SDK's 405.
    @app.api_route(
        "/mcp",
        methods=["GET", "POST", "DELETE"],
        include_in_schema=False,
        dependencies=[Depends(ready)],
    )
    async def mcp_endpoint() -> Response:
        return _Handoff()
