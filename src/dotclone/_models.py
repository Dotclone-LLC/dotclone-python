from __future__ import annotations

from typing import Any, Dict


class DotcloneObject(dict):
    """A JSON object from the API.

    It is a normal ``dict`` (``call["status"]``, ``json.dumps(call)``) that also
    allows attribute access (``call.status``). Nested objects are converted too.
    Unknown keys are kept, so new API fields never break your code.
    """

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError:
            raise AttributeError(f"{type(self).__name__} has no field {name!r}") from None

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value

    def __dir__(self):  # helps editors / REPL autocomplete
        return list(super().__dir__()) + [k for k in self.keys() if isinstance(k, str) and k.isidentifier()]

    def to_dict(self) -> Dict[str, Any]:
        """A plain ``dict`` copy (nested objects included)."""
        return _plain(self)


def _wrap(value: Any) -> Any:
    if isinstance(value, dict) and not isinstance(value, DotcloneObject):
        return DotcloneObject({k: _wrap(v) for k, v in value.items()})
    if isinstance(value, list):
        return [_wrap(v) for v in value]
    return value


def _plain(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value
