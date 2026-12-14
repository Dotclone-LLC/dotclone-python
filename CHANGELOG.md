# Changelog

## 0.1.0 (2026-12-14)

First beta.

- `Dotclone` and `AsyncDotclone` clients with every public endpoint: agents, calls,
  call campaigns, chats, phone numbers, phone providers, text to speech and voices.
- Results as dicts with attribute access; `list_all()` walks every page.
- One error class per status (`AuthenticationError`, `InsufficientCreditsError`,
  `RateLimitError`, ...).
- Automatic retries with backoff; requests that create something are never sent twice.
- `tts.download()` saves generated audio; `voices.clone()` uploads paths, files or bytes.
