"""Small requests wrapper. Requests are never automatically retried."""

from typing import Any, Self

import requests


class HTTPClientError(Exception):
    """Base error; messages deliberately omit URLs, credentials and bodies."""


class RequestTimeout(HTTPClientError):
    """The connection or read timeout expired."""


class TransportError(HTTPClientError):
    """The request failed before a usable response was received."""


class HTTPStatusError(HTTPClientError):
    """An unsuccessful HTTP response; inspect response explicitly if needed."""

    def __init__(self, response: requests.Response) -> None:
        self.response = response
        self.status_code = response.status_code
        super().__init__(f"HTTP request failed with status {self.status_code}")


class InvalidJSONError(HTTPClientError):
    """A successful response did not contain valid JSON."""


class HTTPClient:
    """Reusable session with connect/read timeouts and explicit error handling.

    Use one client per thread. TLS verification stays enabled. Redirects are
    disabled by default so callers can decide whether to follow them.
    """

    def __init__(
        self,
        *,
        timeout: tuple[float, float] = (5.0, 30.0),
        headers: dict[str, str] | None = None,
    ) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        if headers:
            self.session.headers.update(headers)

    def request(self, method: str, url: str, **kwargs: Any) -> requests.Response:
        """Send a request, returning the full response only for 2xx statuses.

        Supports requests arguments such as params, json, data, files, auth,
        headers and timeout. No implicit retries, including for POST.
        """
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("allow_redirects", False)
        try:
            response = self.session.request(method, url, **kwargs)
        except requests.Timeout:
            raise RequestTimeout("HTTP request timed out") from None
        except requests.RequestException:
            raise TransportError("HTTP request failed during transport") from None
        if not 200 <= response.status_code < 300:
            raise HTTPStatusError(response)
        return response

    def get(self, url: str, **kwargs: Any) -> requests.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> requests.Response:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs: Any) -> requests.Response:
        return self.request("PUT", url, **kwargs)

    def patch(self, url: str, **kwargs: Any) -> requests.Response:
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> requests.Response:
        return self.request("DELETE", url, **kwargs)

    def head(self, url: str, **kwargs: Any) -> requests.Response:
        return self.request("HEAD", url, **kwargs)

    def options(self, url: str, **kwargs: Any) -> requests.Response:
        return self.request("OPTIONS", url, **kwargs)

    def request_json(self, method: str, url: str, **kwargs: Any) -> Any:
        """Decode JSON; return None for an empty response (e.g. HTTP 204)."""
        with self.request(method, url, **kwargs) as response:
            if not response.content:
                return None
            try:
                return response.json()
            except requests.exceptions.JSONDecodeError:
                raise InvalidJSONError("HTTP response is not valid JSON") from None

    def close(self) -> None:
        self.session.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
