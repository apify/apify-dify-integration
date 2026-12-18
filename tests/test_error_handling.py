import json
from types import SimpleNamespace

import pytest
from apify_client.errors import ApifyApiError

from utils.error_handling import (
    ToolInvokeError,
    ToolParameterValidationError,
    parse_json_param,
    raise_apify_error,
    raise_apify_response_error,
    raise_unexpected_error,
    require_param,
    validate_number,
    validate_url,
)


@pytest.mark.parametrize("value", [None, 0, 5, 10, 2.5])
def test_validate_number_accepts_values_in_range(value):
    assert validate_number(value, min_val=0, max_val=10) == value


@pytest.mark.parametrize("value", [True, "5", float("nan"), float("inf"), -1, 11])
def test_validate_number_rejects_invalid_values(value):
    with pytest.raises(ToolParameterValidationError):
        validate_number(value, min_val=0, max_val=10)


@pytest.mark.parametrize("url", ["https://example.com", "http://example.com/a/b?q=1", "  https://example.com  "])
def test_validate_url_accepts_http_urls(url):
    assert validate_url(url) == url.strip()


@pytest.mark.parametrize(
    "url",
    [None, "", "   ", "ftp://example.com", "example.com", "https://", "https://.example.com", "https://a.com/../b"],
)
def test_validate_url_rejects_invalid_urls(url):
    with pytest.raises(ToolParameterValidationError):
        validate_url(url)


def test_require_param_returns_value():
    assert require_param({"actorId": "apify/hello"}, "actorId") == "apify/hello"


@pytest.mark.parametrize("params", [{}, {"actorId": ""}, {"actorId": None}])
def test_require_param_rejects_missing_value(params):
    with pytest.raises(ToolParameterValidationError, match="actorId is a required parameter."):
        require_param(params, "actorId")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [(None, {}), ("", {}), ("  ", {}), ('{"a": 1}', {"a": 1}), ("[1, 2]", [1, 2]), ({"a": 1}, {"a": 1})],
)
def test_parse_json_param(raw, expected):
    assert parse_json_param(raw, "bad json") == expected


def test_parse_json_param_rejects_invalid_json():
    with pytest.raises(ToolParameterValidationError, match="bad json"):
        parse_json_param("{not json", "bad json")


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [
        (None, "Apify API error while running Actor: boom"),
        (400, "Apify API error while running Actor: boom"),
        (401, "Apify API error while running Actor: boom (authentication failed - check your Apify token)"),
        (503, "Apify API error while running Actor: boom (Apify is experiencing a server error - please retry later)"),
    ],
)
def test_raise_apify_response_error_message(status_code, expected):
    with pytest.raises(ToolInvokeError) as exc_info:
        raise_apify_response_error("running Actor", "boom", status_code)
    assert str(exc_info.value) == expected


def test_raise_apify_error_uses_api_error_message_and_status():
    body = {"error": {"type": "insufficient-permissions", "message": "Actor not found"}}
    response = SimpleNamespace(status_code=403, text=json.dumps(body), json=lambda: body)
    api_error = ApifyApiError(response, attempt=1)

    with pytest.raises(ToolInvokeError) as exc_info:
        raise_apify_error("running Actor", api_error)

    assert str(exc_info.value) == (
        "Apify API error while running Actor: Actor not found "
        "(access is forbidden - your account may lack permission for this resource)"
    )
    assert exc_info.value.__cause__ is api_error


def test_raise_unexpected_error_wraps_exception():
    cause = RuntimeError("boom")
    with pytest.raises(ToolInvokeError, match="Unexpected error while running Actor: boom") as exc_info:
        raise_unexpected_error("running Actor", cause)
    assert exc_info.value.__cause__ is cause
