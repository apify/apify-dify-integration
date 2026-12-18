import json

import pytest
import requests

from tools.web_fetch import (
    get_web_fetch_error,
    is_retryable,
    parse_formats,
    parse_headers,
    raise_web_fetch_error,
)
from utils.error_handling import ToolInvokeError, ToolParameterValidationError


def make_response(status_code, body=None, text=None):
    response = requests.Response()
    response.status_code = status_code
    if body is not None:
        response._content = json.dumps(body).encode()
    else:
        response._content = (text or "").encode()
    return response


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, []),
        ("", []),
        ("markdown", ["markdown"]),
        (" Markdown , links ,, markdown ", ["markdown", "links"]),
        (["html", "raw"], ["html", "raw"]),
    ],
)
def test_parse_formats(raw, expected):
    assert parse_formats(raw) == expected


@pytest.mark.parametrize("raw", ["markdown,pdf", 42, ["markdown", 1]])
def test_parse_formats_rejects_invalid_input(raw):
    with pytest.raises(ToolParameterValidationError):
        parse_formats(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, {}),
        ('{"Accept-Language": "fr-FR"}', {"Accept-Language": "fr-FR"}),
        ('{"": "dropped", "  ": "dropped", "X-A": "1"}', {"X-A": "1"}),
    ],
)
def test_parse_headers(raw, expected):
    assert parse_headers(raw) == expected


@pytest.mark.parametrize("raw", ["{not json", '["X-A"]', '{"X-A": 1}'])
def test_parse_headers_rejects_invalid_input(raw):
    with pytest.raises(ToolParameterValidationError):
        parse_headers(raw)


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (
            {"code": "UPSTREAM_FETCH_ERROR", "error": "Target returned 500"},
            ("UPSTREAM_FETCH_ERROR", "Target returned 500"),
        ),
        ({"error": {"type": "rate-limit-exceeded", "message": "Too many requests"}}, None),
        ({"code": 500, "error": "x"}, None),
        (None, None),
    ],
)
def test_get_web_fetch_error(body, expected):
    assert get_web_fetch_error(body) == expected


@pytest.mark.parametrize(
    ("status_code", "body", "expected"),
    [
        (200, {}, False),
        (400, {"error": {"type": "invalid-input", "message": "bad"}}, False),
        (429, {"error": {"type": "rate-limit-exceeded", "message": "slow down"}}, True),
        (503, None, True),
        # Web Fetch's own errors are final even on 5xx: the Actor already retried the target.
        (502, {"code": "UPSTREAM_FETCH_ERROR", "error": "Target unreachable"}, False),
    ],
)
def test_is_retryable(status_code, body, expected):
    assert is_retryable(make_response(status_code, body)) is expected


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (
            make_response(502, {"code": "UPSTREAM_FETCH_ERROR", "error": "Target unreachable"}),
            "Target unreachable (Web Fetch error code: UPSTREAM_FETCH_ERROR)",
        ),
        (
            make_response(401, {"error": {"type": "token-not-valid", "message": "Invalid token"}}),
            "Apify API error while fetching URL: Invalid token (authentication failed - check your Apify token)",
        ),
        (
            make_response(400, text="Bad request body"),
            "Apify API error while fetching URL: HTTP 400: Bad request body",
        ),
    ],
)
def test_raise_web_fetch_error(response, expected):
    with pytest.raises(ToolInvokeError) as exc_info:
        raise_web_fetch_error(response)
    assert str(exc_info.value) == expected
