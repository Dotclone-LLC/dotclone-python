# Dotclone Python library

The official Python library for the [Dotclone API](https://dotclone.com/pages/api-reference/):
AI voice and chat agents, phone calls, campaigns, text to speech and voice cloning.

> **Beta (0.1).** Method names follow the API reference and may still change before 1.0.

## Install

The package is not on PyPI yet. Install the beta from GitHub:

```sh
pip install "git+https://github.com/Dotclone-LLC/dotclone-python"
```

Once it is published, this will be `pip install dotclone`.

Python 3.10 or newer. The only dependency is [httpx](https://www.python-httpx.org/).

## Quick start

Create a secret API key in the Dotclone app (**API Keys**), then:

```sh
export DOTCLONE_API_KEY="sk_live_..."
```

```python
from dotclone import Dotclone

client = Dotclone()  # reads DOTCLONE_API_KEY

# Place a call with one of your published agents
call = client.calls.create(
    workflow_id="YOUR_AGENT_ID",
    to_number="+14155551234",
)
print(call.id, call.status)
```

Results are dictionaries that also allow attribute access: `call.status` and
`call["status"]` are the same, and `json.dumps(call)` works.

Keep the secret key on your server. Never put it in a website or mobile app.

## What you can do

| Area | Methods |
|---|---|
| `client.agents` | `list`, `get`, `create`, `update`, `delete`, `publish` |
| `client.calls` | `create`, `list`, `list_all`, `get`, `end`, `delete`, `stats` |
| `client.calls.campaigns` | `create`, `list`, `list_all`, `get`, `update`, `start`, `pause`, `cancel`, `delete` |
| `client.chats` | `start`, `send_message`, `get`, `end`, `list`, `list_all`, `stats` |
| `client.phone_numbers` | `list`, `get`, `update`, `delete`, `get_forwarding`, `set_forwarding`, `create_sip_trunk` |
| `client.phone_providers` | `list`, `get` |
| `client.tts` | `generate`, `multi_voice`, `preview`, `enhance`, `download`, `status`, `voices`, `providers`, `model_settings`, `user_settings`, `update_user_settings` |
| `client.voices` | `list`, `clone`, `delete`, `preview`, `clone_providers` |

Each method matches one endpoint in the [API reference](https://dotclone.com/pages/api-reference/).

### Chat with an agent

```python
chat = client.chats.start(workflow_id="YOUR_CHAT_AGENT_ID", customer_name="Ana")
print(chat.get("greeting"))           # the agent's opening line, if it has one
reply = client.chats.send_message(chat.session_id, "Do you have a table for two tonight?")
print(reply.response)                  # the agent's answer
client.chats.end(chat.session_id, reason="completed")
```

### Text to speech

```python
result = client.tts.generate(
    text="Hello! Thanks for calling.",
    voice_id="EXAVITQu4vr4xnSDxMaL",
    provider="elevenlabs",
    speed=1.0,
)
client.tts.download(result, "hello.mp3")
```

### Clone a voice

```python
voice = client.voices.clone(
    name="My voice",
    provider="elevenlabs",
    audio_files=["sample1.mp3", "sample2.mp3"],  # paths, open files or bytes
)
```

### Call campaigns

```python
campaign = client.calls.campaigns.create(
    name="Appointment reminders",
    workflow_id="YOUR_AGENT_ID",
    phone_numbers=[
        {"phone": "+14155551234", "variables": {"name": "Ana"}},
        "+14155550000",
    ],
    max_concurrent_calls=3,
)
client.calls.campaigns.start(campaign.campaign.id)
```

### Every page of results

`list()` returns one page. `list_all()` walks every page for you:

```python
for call in client.calls.list_all(status="completed", date_range="last_7_days"):
    print(call["to_number"], call.get("duration"))
```

## Async

```python
import asyncio
from dotclone import AsyncDotclone

async def main():
    async with AsyncDotclone() as client:
        agents = await client.agents.list()
        async for chat in client.chats.list_all():
            print(chat["session_id"])

asyncio.run(main())
```

## Errors

Every error is a `dotclone.DotcloneError`. API errors carry `status_code`, `message` and `body`:

| Error | When |
|---|---|
| `BadRequestError` | 400 / 422: a missing or invalid parameter |
| `AuthenticationError` | 401: wrong or revoked key |
| `InsufficientCreditsError` | 402: not enough credit |
| `PermissionDeniedError` | 403 |
| `NotFoundError` | 404 |
| `ConflictError` | 409 |
| `RateLimitError` | 429 (`retry_after` in seconds) |
| `InternalServerError` | 5xx |
| `APIConnectionError` / `APITimeoutError` | no response |

```python
import dotclone

try:
    client.calls.create(workflow_id="...", to_number="+14155551234")
except dotclone.InsufficientCreditsError:
    print("Top up your balance first")
except dotclone.APIStatusError as e:
    print(e.status_code, e.message)
```

## Retries and timeouts

Busy (429) and temporary server errors are retried twice with backoff, honouring
`Retry-After`. Requests that create something (place a call, start a chat,
generate speech) are only retried on 429 or when the connection failed before
sending, so nothing is done twice.

```python
client = Dotclone(timeout=30, max_retries=5)
```

## Configuration

| Argument | Environment variable | Default |
|---|---|---|
| `api_key` | `DOTCLONE_API_KEY` | — |
| `base_url` | `DOTCLONE_BASE_URL` | `https://api.dotclone.com` |
| `timeout` | | 60 seconds |
| `max_retries` | | 2 |
| `http_client` | | your own `httpx.Client` (proxies, TLS) |

## Support

- API reference: https://dotclone.com/pages/api-reference/
- Email: support@dotclone.com
- Issues: https://github.com/Dotclone-LLC/dotclone-python/issues

## License

MIT
