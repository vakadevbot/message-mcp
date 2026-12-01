"""Load delivery settings from TOML without exposing configuration contents."""

import os
from pathlib import Path
import tomllib
from urllib.parse import urlsplit


class ConfigError(Exception):
    """Missing or invalid application configuration."""


def load_url() -> str:
    path = Path(os.environ.get("MESSAGE_MCP_CONFIG", "config.toml"))
    try:
        with path.open("rb") as file:
            config = tomllib.load(file)
    except OSError:
        raise ConfigError("Cannot read config file; set MESSAGE_MCP_CONFIG or create config.toml") from None
    except tomllib.TOMLDecodeError:
        raise ConfigError("Config file must contain valid TOML") from None

    url = config.get("url")
    if not isinstance(url, str) or not url or any(c.isspace() for c in url):
        raise ConfigError("Config 'url' must be an absolute HTTP(S) URL")
    try:
        parsed = urlsplit(url)
        valid = parsed.scheme in {"http", "https"} and bool(parsed.hostname)
        port = parsed.port
        valid = valid and (port is None or port > 0) and not parsed.fragment
    except ValueError:
        valid = False
    if not valid:
        raise ConfigError("Config 'url' must be an absolute HTTP(S) URL without a fragment")
    return url
