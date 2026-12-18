from endpoints.apify_webhook import ApifyWebhookEndpoint


def flatten(data):
    # `_flatten_dict` doesn't use the session, so the endpoint is created without one.
    return ApifyWebhookEndpoint.__new__(ApifyWebhookEndpoint)._flatten_dict(data)


def test_flatten_dict_joins_nested_keys_with_double_underscore():
    payload = {
        "eventType": "ACTOR.RUN.SUCCEEDED",
        "eventData": {"actorId": "actor-1", "actorRunId": "run-1"},
        "resource": {"defaultDatasetId": "dataset-1", "stats": {"computeUnits": 0.5}},
    }

    assert flatten(payload) == {
        "eventType": "ACTOR.RUN.SUCCEEDED",
        "eventData__actorId": "actor-1",
        "eventData__actorRunId": "run-1",
        "resource__defaultDatasetId": "dataset-1",
        "resource__stats__computeUnits": 0.5,
    }


def test_flatten_dict_indexes_list_items():
    assert flatten({"tags": ["a", {"name": "b"}]}) == {"tags__0": "a", "tags__1__name": "b"}


def test_flatten_dict_keeps_scalars_and_none():
    assert flatten({"query": "hi", "count": 3, "missing": None, "ok": True}) == {
        "query": "hi",
        "count": 3,
        "missing": None,
        "ok": True,
    }
