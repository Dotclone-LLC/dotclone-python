import asyncio
import json

import httpx
import pytest

import dotclone
from dotclone import AsyncDotclone, Dotclone

KEY = "sk_live_test_123"


class Recorder:
    """A fake API: returns queued responses and records the requests."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        r = self.responses.pop(0) if self.responses else httpx.Response(200, json={})
        return r(request) if callable(r) else r


def make(*responses, **kw):
    rec = Recorder(*responses)
    client = Dotclone(KEY, base_url="https://api.test", http_client=httpx.Client(transport=httpx.MockTransport(rec)), **kw)
    return client, rec


def body(req):
    return json.loads(req.content) if req.content else None


# ---- setup -----------------------------------------------------------------

def test_needs_a_key(monkeypatch):
    monkeypatch.delenv("DOTCLONE_API_KEY", raising=False)
    with pytest.raises(ValueError, match="DOTCLONE_API_KEY"):
        Dotclone()


def test_reads_env(monkeypatch):
    monkeypatch.setenv("DOTCLONE_API_KEY", KEY)
    monkeypatch.setenv("DOTCLONE_BASE_URL", "http://localhost:8000/")
    c = Dotclone()
    assert c.api_key == KEY and c.base_url == "http://localhost:8000"


def test_rejects_public_key():
    with pytest.raises(ValueError, match="public key"):
        Dotclone("pk_live_abc")


# ---- requests --------------------------------------------------------------

def test_create_call_request():
    c, rec = make(httpx.Response(201, json={"success": True, "call": {"id": "c1", "status": "initiating"}}))
    r = c.calls.create(workflow_id="w1", to_number="+14155551234")
    req = rec.requests[0]
    assert req.method == "POST" and str(req.url) == "https://api.test/v1/calls/create"
    assert req.headers["authorization"] == f"Bearer {KEY}"
    assert req.headers["user-agent"].startswith("dotclone-python/")
    assert body(req) == {"workflow_id": "w1", "to_number": "+14155551234"}  # None values dropped
    assert r.call.id == "c1" and r["call"]["status"] == "initiating"
    assert isinstance(r, dict)


def test_scheduled_datetime_must_have_timezone():
    import datetime as dt
    c, rec = make()
    with pytest.raises(ValueError, match="timezone"):
        c.calls.create(workflow_id="w", to_number="+1", scheduled_at=dt.datetime(2030, 1, 1, 9))
    c.calls.create(workflow_id="w", to_number="+1", scheduled_at=dt.datetime(2030, 1, 1, 9, tzinfo=dt.timezone.utc))
    assert body(rec.requests[0])["scheduled_at"] == "2030-01-01T09:00:00+00:00"


def test_query_params_and_bools():
    c, rec = make()
    c.voices.list(provider="elevenlabs", include_inactive=True)
    c.calls.list(page=2, status=None, date_range="today")
    assert rec.requests[0].url.params["include_inactive"] == "true"
    assert dict(rec.requests[1].url.params) == {"page": "2", "date_range": "today"}


def test_ids_are_escaped():
    c, rec = make()
    c.calls.get("a/b?c")
    assert rec.requests[0].url.raw_path == b"/v1/calls/a%2Fb%3Fc"
    with pytest.raises(ValueError):
        c.agents.get("")


def test_tts_settings_shortcuts():
    c, rec = make(httpx.Response(200, json={"audio_url": "https://cdn.test/a.mp3"}))
    c.tts.generate(text="hi", voice_id="v", speed=1.2, settings={"style": 0.1})
    assert body(rec.requests[0]) == {"text": "hi", "voice_id": "v", "settings": {"style": 0.1, "speed": 1.2}}


def test_download_sends_no_key(tmp_path):
    c, rec = make(httpx.Response(200, content=b"ID3audio", headers={"content-type": "audio/mpeg"}))
    out = tmp_path / "a.mp3"
    data = c.tts.download({"audio_url": "https://cdn.test/a.mp3"}, out)
    assert data == b"ID3audio" and out.read_bytes() == b"ID3audio"
    assert "authorization" not in rec.requests[0].headers


def test_clone_uploads_files(tmp_path):
    f = tmp_path / "me.mp3"
    f.write_bytes(b"abc")
    c, rec = make()
    c.voices.clone(name="Me", provider="elevenlabs", audio_files=[str(f), ("two.wav", b"xyz")], tags=["warm", "calm"])
    req = rec.requests[0]
    assert req.headers["content-type"].startswith("multipart/form-data")
    raw = req.content
    assert raw.count(b'name="audio_files"') == 2 and b'filename="me.mp3"' in raw and b'filename="two.wav"' in raw
    assert b'name="tags"\r\n\r\nwarm,calm' in raw and b'name="description"' not in raw


def test_campaign_update_is_patch():
    c, rec = make()
    c.calls.campaigns.update("k1", name="New", max_retries=None)
    assert rec.requests[0].method == "PATCH" and body(rec.requests[0]) == {"name": "New"}


# ---- errors ----------------------------------------------------------------

@pytest.mark.parametrize("status,payload,cls,msg", [
    (400, {"success": False, "error": "to_number is required"}, dotclone.BadRequestError, "to_number is required"),
    (400, {"agent_name": ["This field is required."]}, dotclone.BadRequestError, "agent_name: This field is required."),
    (401, {"detail": "Invalid API key."}, dotclone.AuthenticationError, "Invalid API key."),
    (402, {"error": "Insufficient credits"}, dotclone.InsufficientCreditsError, "Insufficient credits"),
    (404, {"detail": "Not found."}, dotclone.NotFoundError, "Not found."),
    (409, {"error": "Credits changed; please retry."}, dotclone.ConflictError, "Credits changed"),
])
def test_error_mapping(status, payload, cls, msg):
    c, _ = make(httpx.Response(status, json=payload))
    with pytest.raises(cls) as e:
        c.agents.create(agent_name="x")
    assert e.value.status_code == status and msg in e.value.message and e.value.body == payload


def test_html_error_page_is_not_the_message():
    c, _ = make(httpx.Response(500, text="<html>boom</html>", headers={"content-type": "text/html"}), max_retries=0)
    with pytest.raises(dotclone.InternalServerError, match="HTTP 500"):
        c.calls.list()


# ---- retries ---------------------------------------------------------------

def test_get_is_retried_on_502(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    c, rec = make(httpx.Response(502), httpx.Response(200, json={"ok": 1}))
    assert c.calls.stats().ok == 1 and len(rec.requests) == 2


def test_post_is_not_retried_on_502(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    c, rec = make(httpx.Response(502), httpx.Response(200, json={}))
    with pytest.raises(dotclone.InternalServerError):
        c.calls.create(workflow_id="w", to_number="+1")
    assert len(rec.requests) == 1  # never place a call twice


def test_429_is_retried_with_retry_after(monkeypatch):
    waits = []
    monkeypatch.setattr("time.sleep", waits.append)
    c, rec = make(httpx.Response(429, headers={"Retry-After": "3"}, json={"detail": "slow down"}), httpx.Response(200, json={}))
    c.calls.create(workflow_id="w", to_number="+1")
    assert waits == [3.0] and len(rec.requests) == 2


def test_rate_limit_error_after_retries(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    c, rec = make(*[httpx.Response(429, headers={"Retry-After": "7"}) for _ in range(3)])
    with pytest.raises(dotclone.RateLimitError) as e:
        c.calls.list()
    assert e.value.retry_after == 7 and len(rec.requests) == 3


def test_connection_error(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)

    def down(request):
        raise httpx.ConnectError("refused", request=request)
    c, rec = make(down, down, down)
    with pytest.raises(dotclone.APIConnectionError):
        c.calls.create(workflow_id="w", to_number="+1")
    assert len(rec.requests) == 3  # not sent, so safe to retry


def test_timeout_on_post_not_retried(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)

    def slow(request):
        raise httpx.ReadTimeout("slow", request=request)
    c, rec = make(slow, slow)
    with pytest.raises(dotclone.APITimeoutError):
        c.chats.send_message("s1", "hi")
    assert len(rec.requests) == 1


# ---- paging ----------------------------------------------------------------

def _pages(request):
    p = int(request.url.params.get("page", 1))
    return httpx.Response(200, json={"count": 5, "page": p, "page_size": 2, "total_pages": 3,
                                     "results": [{"n": i} for i in range((p - 1) * 2, min(p * 2, 5))]})


def test_list_all_walks_pages():
    c, rec = make(_pages, _pages, _pages)
    assert [x.n for x in c.calls.list_all(page_size=2, status="completed")] == [0, 1, 2, 3, 4]
    assert [r.url.params["page"] for r in rec.requests] == ["1", "2", "3"]
    assert all(r.url.params["status"] == "completed" for r in rec.requests)


def test_campaign_list_all_uses_offset():
    def camp(request):
        off = int(request.url.params["offset"])
        return httpx.Response(200, json={"success": True, "total": 3, "campaigns": [{"i": i} for i in range(off, min(off + 2, 3))]})
    c, rec = make(camp, camp)
    assert [x.i for x in c.calls.campaigns.list_all(page_size=2)] == [0, 1, 2]
    assert [r.url.params["offset"] for r in rec.requests] == ["0", "2"]


# ---- async -----------------------------------------------------------------

def test_async_client():
    rec = Recorder(httpx.Response(200, json=[{"id": "a"}]), _pages, _pages, _pages)

    async def run():
        async with AsyncDotclone(KEY, base_url="https://api.test",
                                 http_client=httpx.AsyncClient(transport=httpx.MockTransport(rec))) as c:
            agents = await c.agents.list()
            items = [x.n async for x in c.chats.list_all(page_size=2)]
            return agents, items
    agents, items = asyncio.run(run())
    assert agents[0].id == "a" and items == [0, 1, 2, 3, 4]
    assert str(rec.requests[1].url).startswith("https://api.test/v1/chats?")


def test_object_helpers():
    o = dotclone.DotcloneObject({"a": {"b": [{"c": 1}]}})
    from dotclone._models import _wrap
    w = _wrap({"a": {"b": [{"c": 1}]}})
    assert w.a.b[0].c == 1 and w.to_dict() == {"a": {"b": [{"c": 1}]}}
    with pytest.raises(AttributeError):
        _ = o.missing


def test_403_invalid_key_is_authentication_error():
    c, _ = make(httpx.Response(403, json={"detail": "Invalid API key."}))
    with pytest.raises(dotclone.AuthenticationError):
        c.agents.list()
    c, _ = make(httpx.Response(403, json={"detail": "You do not have permission to perform this action."}))
    with pytest.raises(dotclone.PermissionDeniedError):
        c.agents.list()
