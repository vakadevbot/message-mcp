"""MCP stdio entry point. Do not write application logs to stdout."""

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from message_mcp import sender
from message_mcp.http import HTTPClientError

mcp = FastMCP("message-mcp")


@mcp.tool()
def send_message(text: str) -> str:
    """Send a nonblank text message using the configured delivery integration."""
    if not text.strip():
        raise ToolError("Message text must not be blank")
    try:
        return sender.send_message(text)
    except NotImplementedError:
        raise ToolError("Message delivery is not implemented yet") from None
    except HTTPClientError as exc:
        raise ToolError(str(exc)) from None


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
