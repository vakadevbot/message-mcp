import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class OutputLogTests(unittest.TestCase):
    def run_child(self, code, directory):
        command = [sys.executable, '-c', code]
        launcher = (
            'from pathlib import Path; '
            'from message_mcp.output_log import run_logged; '
            f'raise SystemExit(run_logged({command!r}, Path({str(directory)!r})))'
        )
        return subprocess.run(
            [sys.executable, '-c', launcher], input=b'', capture_output=True,
            cwd=directory, timeout=15,
        )

    def test_text_binary_and_native_output_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            code = (
                'import os, sys; '
                'print("Привет stdout", flush=True); '
                'print("Привет stderr", file=sys.stderr, flush=True); '
                'sys.stdout.buffer.write(b"binary stdout\\n"); sys.stdout.flush(); '
                'os.write(2, b"native stderr\\n")'
            )
            result = self.run_child(code, directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, f'Привет stdout{os.linesep}binary stdout\n'.encode())
            self.assertEqual(result.stderr, f'Привет stderr{os.linesep}native stderr\n'.encode())
            logs = list(Path(directory).glob('*.txt'))
            self.assertEqual(len(logs), 1)
            content = logs[0].read_text(encoding='utf-8')
            for line in (result.stdout + result.stderr).decode().splitlines():
                self.assertIn(line, content)
            # A second launch creates its own log instead of overwriting the first.
            self.run_child('print("second run")', directory)
            self.assertEqual(len(list(Path(directory).glob('*.txt'))), 2)
            self.assertEqual(logs[0].read_text(encoding='utf-8'), content)

    def test_traceback_and_failure_exit_code(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_child('raise RuntimeError("delivery failed")', directory)
            self.assertEqual(result.returncode, 1)
            content = next(Path(directory).glob('*.txt')).read_bytes()
            self.assertEqual(content, result.stderr)
            self.assertIn(b'RuntimeError: delivery failed', content)

    def test_default_directory_is_project_logs_from_another_cwd(self):
        from message_mcp.output_log import PROJECT_ROOT

        logs = PROJECT_ROOT / 'logs'
        before = set(logs.glob('*.txt'))
        with tempfile.TemporaryDirectory() as directory:
            # A real MCP initialize request, followed by EOF.
            request = {'jsonrpc': '2.0', 'id': 42, 'method': 'initialize', 'params': {
                'protocolVersion': '2024-11-05', 'capabilities': {},
                'clientInfo': {'name': 'log-test', 'version': '1'},
            }}
            result = subprocess.run(
                [sys.executable, '-m', 'message_mcp.server'],
                input=(json.dumps(request) + '\n').encode(), capture_output=True,
                cwd=directory, timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            response = json.loads(result.stdout)
            self.assertEqual(response['id'], 42)
            self.assertIn('result', response)
            self.assertFalse((Path(directory) / 'logs').exists())
        created = set(logs.glob('*.txt')) - before
        self.assertEqual(len(created), 1)
        content = created.pop().read_bytes()
        self.assertIn(result.stdout, content)
        if result.stderr:
            self.assertIn(result.stderr, content)
