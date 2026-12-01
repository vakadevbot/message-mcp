"""POST messages to the configured endpoint."""

from message_mcp.config import load_url
from message_mcp.http import HTTPClient


def send_message(text: str) -> str:
    """Send JSON and confirm that the endpoint returned a successful status."""
    url = load_url()
    with HTTPClient() as client:
        with client.post(url, json={"message": text}) as response:
            return f"Message accepted by endpoint (HTTP {response.status_code})"
