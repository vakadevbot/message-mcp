import sys
import unittest
from unittest.mock import patch

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from message_mcp.server import send_message


class ServerTests(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_protocol_and_tool_errors(self):
        params = StdioServerParameters(command=sys.executable, args=['-m', 'message_mcp.server'])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                self.assertEqual([tool.name for tool in tools], ['send_message'])
                self.assertEqual(tools[0].inputSchema['required'], ['text'])
                for text, expected in [('hello', 'not implemented'), ('   ', 'must not be blank')]:
                    result = await session.call_tool('send_message', {'text': text})
                    self.assertTrue(result.isError)
                    self.assertIn(expected, result.content[0].text)
                result = await session.call_tool('send_message', {})
                self.assertTrue(result.isError)

    def test_sender_receives_original_text(self):
        with patch('message_mcp.sender.send_message', return_value='message-id') as sender:
            self.assertEqual(send_message(' hello\n'), 'message-id')
            sender.assert_called_once_with(' hello\n')


if __name__ == '__main__':
    unittest.main()
