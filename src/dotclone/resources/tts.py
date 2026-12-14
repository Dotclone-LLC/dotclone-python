from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Union

from ._base import Resource, merge, seg

PathLike = Union[str, "os.PathLike[str]"]


def _settings(settings: Optional[Dict[str, Any]], **quick: Any) -> Optional[Dict[str, Any]]:
    out = dict(settings or {})
    out.update({k: v for k, v in quick.items() if v is not None})
    return out or None


class TTS(Resource):
    """Text to speech."""

    def generate(
        self,
        *,
        text: str,
        voice_id: str,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        speed: Optional[float] = None,
        stability: Optional[float] = None,
        similarity_boost: Optional[float] = None,
        settings: Optional[Dict[str, Any]] = None,
        noise_type: Optional[str] = None,
        noise_volume: Optional[float] = None,
    ) -> Any:
        """Turn text into speech. Returns ``audio_url``, ``tts_id`` and ``credits_used``;
        save the audio with :meth:`download`. Uses credit.

        ``speed``, ``stability`` and ``similarity_boost`` are shortcuts for
        ``settings={...}``.
        """
        body = merge(dict(text=text, voice_id=voice_id, provider=provider, model=model,
                          settings=_settings(settings, speed=speed, stability=stability, similarity_boost=similarity_boost),
                          noise_type=noise_type, noise_volume=noise_volume), {})
        return self._req("POST", "/v1/tts/generate", json=body)

    def multi_voice(self, *, segments: List[Dict[str, Any]], settings: Optional[Dict[str, Any]] = None) -> Any:
        """One audio file from several voices.
        ``segments``: ``[{"text": "...", "voice_id": "...", "provider": "elevenlabs"}, ...]``. Uses credit."""
        return self._req("POST", "/v1/tts/multi-voice", json=merge(dict(segments=segments, settings=settings), {}))

    def preview(
        self,
        *,
        voice_id: str,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        text: Optional[str] = None,
        settings: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """A short sample of a voice."""
        return self._req("POST", "/v1/tts/preview", json=merge(dict(voice_id=voice_id, provider=provider, model=model,
                                                                     text=text, settings=settings), {}))

    def enhance(self, *, text: str, provider: Optional[str] = None, model: Optional[str] = None) -> Any:
        """Add pauses and emotion tags so the text sounds more natural."""
        return self._req("POST", "/v1/tts/enhance", json=merge(dict(text=text, provider=provider, model=model), {}))

    def status(self, tts_id: Union[int, str]) -> Any:
        return self._req("GET", f"/v1/tts/status/{seg(tts_id)}")

    def voices(self, *, provider: Optional[str] = None, model: Optional[str] = None) -> Any:
        return self._req("GET", "/v1/tts/voices", params={"provider": provider, "model": model})

    def providers(self) -> Any:
        return self._req("GET", "/v1/tts/providers")

    def model_settings(self, model_id: str) -> Any:
        """Which settings (speed, stability, ...) a model supports, with their ranges."""
        return self._req("GET", f"/v1/tts/model-settings/{seg(model_id)}")

    def user_settings(self) -> Any:
        return self._req("GET", "/v1/tts/user-settings")

    def update_user_settings(self, **fields: Any) -> Any:
        """Save your default provider, model, voice and settings."""
        return self._req("POST", "/v1/tts/user-settings", json=merge({}, fields))

    def download(self, audio: Union[str, Dict[str, Any]], path: Optional[PathLike] = None) -> Any:
        """Fetch generated audio. ``audio`` is a result from :meth:`generate` /
        :meth:`multi_voice` / :meth:`preview`, or an audio URL.

        Returns the bytes, and also writes them to ``path`` when given.
        """
        url = audio if isinstance(audio, str) else (audio.get("audio_url") or audio.get("preview_url") or audio.get("url"))
        if not url:
            raise ValueError("No audio URL found in this result.")

        def save(data: bytes) -> bytes:
            if path is not None:
                with open(path, "wb") as f:
                    f.write(data)
            return data

        if self._c._is_async:
            async def run():
                return save(await self._c._download(url))
            return run()
        return save(self._c._download(url))
