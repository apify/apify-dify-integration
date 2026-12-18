import pytest

# Private module, but it is the model `actor.call()` / `task.call()` return. If an apify-client upgrade moves or
# reshapes it, this test should fail so the upgrade gets a closer look.
from apify_client._models import Run

from tools.client import run_to_dict

RUN_RESPONSE = {
    "id": "run-1",
    "actId": "actor-1",
    "userId": "user-1",
    "startedAt": "2026-12-01T10:00:00.000Z",
    "status": "SUCCEEDED",
    "meta": {"origin": "API"},
    "stats": {},
    "options": {"build": "latest", "timeoutSecs": 300, "memoryMbytes": 1024, "diskMbytes": 2048},
    "buildId": "build-1",
    "defaultKeyValueStoreId": "store-1",
    "defaultDatasetId": "dataset-1",
    "defaultRequestQueueId": "queue-1",
    "containerUrl": "https://run-1.runs.apify.net",
}


def make_run(**overrides):
    return Run.model_validate({**RUN_RESPONSE, **overrides})


def test_run_to_dict_returns_camel_case_json_dict():
    payload = run_to_dict(make_run())

    assert payload["id"] == "run-1"
    assert payload["status"] == "SUCCEEDED"
    assert payload["defaultDatasetId"] == "dataset-1"
    assert payload["defaultKeyValueStoreId"] == "store-1"
    assert payload["startedAt"] == "2026-12-01T10:00:00Z"
    assert payload["options"]["memoryMbytes"] == 1024
    assert "default_dataset_id" not in payload


@pytest.mark.parametrize(
    ("container_url", "expected"),
    [
        ("https://run-1.runs.apify.net", "https://run-1.runs.apify.net"),
        ("https://run-1.runs.apify.net/", "https://run-1.runs.apify.net"),
        ("https://run-1.runs.apify.net/path/", "https://run-1.runs.apify.net/path/"),
        (None, None),
    ],
)
def test_run_to_dict_strips_only_root_slash_from_container_url(container_url, expected):
    assert run_to_dict(make_run(containerUrl=container_url))["containerUrl"] == expected
