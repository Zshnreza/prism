"""End-to-end HTTP contract tests through the real FastAPI app.

Exercises auth, the OpenAI-compatible response shape, caching behaviour observed
at the API boundary, admin analytics, and key minting.
"""

from __future__ import annotations


def _payload(content="hello prism"):
    return {"model": "gpt-4o", "messages": [{"role": "user", "content": content}]}


def test_health_is_public(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_chat_requires_auth(client):
    r = client.post("/v1/chat/completions", json=_payload())
    assert r.status_code == 401


def test_chat_completion_openai_shape(client, auth_headers):
    r = client.post("/v1/chat/completions", json=_payload(), headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["object"] == "chat.completion"
    assert body["choices"][0]["message"]["role"] == "assistant"
    assert body["choices"][0]["message"]["content"]
    assert body["usage"]["total_tokens"] > 0
    # Prism observability annotations present:
    assert body["prism_provider"] == "openai"
    assert body["prism_cached"] is False
    assert body["prism_cost_usd"] >= 0


def test_second_identical_request_is_served_from_cache(client, auth_headers):
    first = client.post("/v1/chat/completions", json=_payload("cache me"), headers=auth_headers)
    second = client.post("/v1/chat/completions", json=_payload("cache me"), headers=auth_headers)
    assert first.json()["prism_cached"] is False
    assert second.json()["prism_cached"] is True
    assert second.json()["prism_cost_usd"] == 0.0


def test_unknown_model_is_400(client, auth_headers):
    r = client.post(
        "/v1/chat/completions",
        json={"model": "no-such-model", "messages": [{"role": "user", "content": "x"}]},
        headers=auth_headers,
    )
    assert r.status_code == 400


def test_streaming_is_not_yet_supported(client, auth_headers):
    payload = _payload() | {"stream": True}
    r = client.post("/v1/chat/completions", json=payload, headers=auth_headers)
    assert r.status_code == 501


def test_models_catalogue(client):
    r = client.get("/v1/models")
    assert r.status_code == 200
    ids = {m["id"] for m in r.json()["data"]}
    assert "gpt-4o" in ids and "claude-3-5-sonnet" in ids


def test_admin_analytics_requires_master_key(client):
    # A minted (non-master) key must be rejected on admin routes.
    r = client.get("/v1/analytics/summary", headers={"Authorization": "Bearer sk-prism-fake"})
    assert r.status_code == 401


def test_admin_summary_and_key_minting(client, auth_headers):
    # Generate some traffic first.
    client.post("/v1/chat/completions", json=_payload("one"), headers=auth_headers)
    client.post("/v1/chat/completions", json=_payload("two"), headers=auth_headers)

    summary = client.get("/v1/analytics/summary?hours=24", headers=auth_headers)
    assert summary.status_code == 200
    assert summary.json()["requests"] >= 2

    minted = client.post(
        "/v1/keys", json={"project": "team-search", "rpm": 120}, headers=auth_headers
    )
    assert minted.status_code == 201
    new_key = minted.json()["api_key"]
    assert new_key.startswith("sk-prism-")

    # The freshly minted key should now authenticate on the chat endpoint.
    r = client.post(
        "/v1/chat/completions",
        json=_payload("via new key"),
        headers={"Authorization": f"Bearer {new_key}"},
    )
    assert r.status_code == 200
