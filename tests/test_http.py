import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

import requests

from message_mcp.http import (
    HTTPClient, HTTPStatusError, InvalidJSONError, RequestTimeout, TransportError,
)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        status = {'/error': 503, '/empty': 204, '/redirect': 302}.get(self.path, 200)
        self.send_response(status)
        self.end_headers()
        if self.path != '/empty':
            self.wfile.write(b'invalid' if self.path == '/invalid' else b'{"ok": true}')

    def do_POST(self):
        body = self.rfile.read(int(self.headers['Content-Length']))
        self.send_response(201)
        self.end_headers()
        self.wfile.write(body)


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        self.client = HTTPClient()
        self.addCleanup(self.client.close)

    def test_json_and_post(self):
        self.assertEqual(self.client.request_json('GET', self.url), {'ok': True})
        self.assertEqual(self.client.request_json('POST', self.url, json={'text': 'Привет'}), {'text': 'Привет'})

    def test_empty_and_invalid_json(self):
        self.assertIsNone(self.client.request_json('GET', self.url + '/empty'))
        with self.assertRaises(InvalidJSONError):
            self.client.request_json('GET', self.url + '/invalid')

    def test_status_and_redirect(self):
        for path, status in [('/error', 503), ('/redirect', 302)]:
            with self.assertRaises(HTTPStatusError) as caught:
                self.client.get(self.url + path)
            self.assertEqual(caught.exception.status_code, status)
            caught.exception.response.close()

    def test_timeout_and_transport_errors_are_sanitized_and_not_retried(self):
        for error, expected in [(requests.Timeout('secret'), RequestTimeout),
                                (requests.ConnectionError('secret'), TransportError)]:
            with patch.object(self.client.session, 'request', side_effect=error) as request:
                with self.assertRaises(expected) as caught:
                    self.client.post(self.url, json={'text': 'hello'})
                self.assertNotIn('secret', str(caught.exception))
                request.assert_called_once()
                self.assertEqual(request.call_args.kwargs['timeout'], (5.0, 30.0))

    def test_methods_forward_arguments(self):
        for method in ('get', 'post', 'put', 'patch', 'delete', 'head', 'options'):
            with patch.object(self.client.session, 'request') as request:
                request.return_value.status_code = 200
                getattr(self.client, method)(self.url, params={'q': 'x'}, timeout=2)
                request.assert_called_once_with(method.upper(), self.url, params={'q': 'x'}, timeout=2, allow_redirects=False)


if __name__ == '__main__':
    unittest.main()
