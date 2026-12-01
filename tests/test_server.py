import sys
import tempfile
from pathlib import Path
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import unittest
from unittest.mock import patch

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from message_mcp.server import send_message


class ServerTests(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_protocol_and_tool_errors(self):
        params = StdioServerParameters(command=sys.executable, args=['-m', 'message_mcp.server'],
                                       env={'MESSAGE_MCP_CONFIG': '/nonexistent/message-mcp-test.toml'})
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                self.assertEqual([tool.name for tool in tools], ['send_message'])
                self.assertEqual(tools[0].inputSchema['required'], ['text'])
                for text, expected in [('hello', 'Cannot read config'), ('   ', 'must not be blank')]:
                    result = await session.call_tool('send_message', {'text': text})
                    self.assertTrue(result.isError)
                    self.assertIn(expected, result.content[0].text)
                result = await session.call_tool('send_message', {})
                self.assertTrue(result.isError)

    async def test_stdio_sends_json_to_configured_url(self):
        received = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = self.rfile.read(int(self.headers['Content-Length']))
                received.append((self.path, self.headers['Content-Type'], json.loads(body)))
                self.send_response(503 if self.path == '/fail' else 204)
                self.end_headers()

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as directory:
                config = Path(directory) / 'config.toml'
                config.write_text(f'url = "http://127.0.0.1:{server.server_port}/messages"')
                params = StdioServerParameters(
                    command=sys.executable, args=['-m', 'message_mcp.server'],
                    env={'MESSAGE_MCP_CONFIG': str(config)},
                )
                async with stdio_client(params) as (read, write):
                    async with ClientSession(read, write) as session:
                        await session.initialize()
                        text = ' Привет\n"мир" '
                        result = await session.call_tool('send_message', {'text': text})
                        self.assertFalse(result.isError)
                        self.assertIn('HTTP 204', result.content[0].text)
                        self.assertEqual(received, [('/messages', 'application/json', {'message': text})])
                        config.write_text(f'url = "http://127.0.0.1:{server.server_port}/fail"')
                        result = await session.call_tool('send_message', {'text': 'test'})
                        self.assertTrue(result.isError)
                        self.assertIn('503', result.content[0].text)
                        self.assertEqual(len(received), 2)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_sender_receives_original_text(self):
        with patch('message_mcp.sender.send_message', return_value='message-id') as sender:
            self.assertEqual(send_message(' hello\n'), 'message-id')
            sender.assert_called_once_with(' hello\n')


if __name__ == '__main__':
    unittest.main()
