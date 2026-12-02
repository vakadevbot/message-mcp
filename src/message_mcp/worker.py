"""Internal stdio worker; launched by the entry point with output capture."""

from message_mcp.server import mcp


if __name__ == "__main__":
    mcp.run(transport="stdio")
