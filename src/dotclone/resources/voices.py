from __future__ import annotations

import mimetypes
import os
from typing import IO, Any, List, Optional, Sequence, Tuple, Union

from ._base import Resource, seg

AudioFile = Union[str, "os.PathLike[str]", bytes, IO[bytes], Tuple[str, Union[bytes, IO[bytes]]]]


def _file(item: AudioFile, n: int) -> Tuple[str, Tuple[str, bytes, str]]:
    if isinstance(item, tuple):
        name, content = item
        data = content if isinstance(content, bytes) else content.read()
    elif isinstance(item, (str, os.PathLike)):
        name = os.path.basename(os.fspath(item))
        with open(item, "rb") as f:
            data = f.read()
    elif isinstance(item, bytes):
        name, data = f"sample{n}.mp3", item
    else:
        name = os.path.basename(getattr(item, "name", "") or f"sample{n}.mp3")
        data = item.read()
    mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    return ("audio_files", (name, data, mime))


class Voices(Resource):
    """Cloned (custom) voices."""

    def list(self, *, provider: Optional[str] = None, include_inactive: Optional[bool] = None) -> Any:
        return self._req("GET", "/v1/voices", params={"provider": provider, "include_inactive": include_inactive})

    def clone(
        self,
        *,
        name: str,
        provider: str,
        audio_files: Union[AudioFile, Sequence[AudioFile]],
        description: Optional[str] = None,
        language: Optional[str] = None,
        gender: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Any:
        """Clone a voice from one or more recordings (MP3, WAV, M4A, OGG).

        ``audio_files``: file paths, open files, bytes, or ``(filename, data)``
        pairs. ``provider``: ``elevenlabs`` or ``minimax``. Needs a plan with
        voice cloning and uses a voice slot.
        """
        items = list(audio_files) if isinstance(audio_files, (list, tuple)) and not (
            len(audio_files) == 2 and isinstance(audio_files[0], str) and isinstance(audio_files[1], (bytes, bytearray))
        ) else [audio_files]
        if not items:
            raise ValueError("audio_files needs at least one recording.")
        files = [_file(x, i + 1) for i, x in enumerate(items)]
        data = {"name": name, "provider": provider, "description": description, "language": language, "gender": gender}
        if tags:
            data["tags"] = ",".join(tags)
        return self._req("POST", "/v1/voices/clone", data=data, files=files)

    def delete(self, voice_id: str) -> Any:
        return self._req("DELETE", f"/v1/voices/{seg(voice_id)}")

    def preview(self, *, voice_id: str, provider: Optional[str] = None, language: Optional[str] = None) -> Any:
        return self._req("POST", "/v1/agent/voices/preview", json={k: v for k, v in
                         dict(voice_id=voice_id, provider=provider, language=language).items() if v is not None})

    def clone_providers(self) -> Any:
        """Providers that support cloning, with their limits."""
        return self._req("GET", "/v1/agent/voices/clone-providers")
