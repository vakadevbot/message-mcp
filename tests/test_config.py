import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from message_mcp.config import ConfigError, load_url


class ConfigTests(unittest.TestCase):
    def test_config_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'config.toml'
            with patch.dict(os.environ, {'MESSAGE_MCP_CONFIG': str(path)}):
                with self.assertRaises(ConfigError):
                    load_url()
                for content in ('broken = [', '', 'url = 42', 'url = ""',
                                'url = "file:///tmp/test"', 'url = "https://"',
                                'url = "https://example.com:bad"',
                                'url = "https://example.com/#fragment"'):
                    with self.subTest(content=content):
                        path.write_text(content)
                        with self.assertRaises(ConfigError):
                            load_url()
                path.write_text('url = "https://example.com/messages?key=value"')
                self.assertEqual(load_url(), 'https://example.com/messages?key=value')
