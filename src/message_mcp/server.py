"""MCP stdio entry point. Do not write application logs to stdout."""

import sys

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from message_mcp import sender
from message_mcp.config import ConfigError
from message_mcp.http import HTTPClientError
from message_mcp.output_log import run_logged

mcp = FastMCP("message-mcp")


@mcp.tool()
def send_message(text: str) -> str:
    """Send a nonblank text message using the configured delivery integration."""
    if not text.strip():
        raise ToolError("Message text must not be blank")
    try:
        return sender.send_message(text)
    except (HTTPClientError, ConfigError) as exc:
        raise ToolError(str(exc)) from None


def main() -> None:
    raise SystemExit(run_logged([sys.executable, "-m", "message_mcp.worker"]))


if __name__ == "__main__":
    main()
