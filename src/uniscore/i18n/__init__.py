"""Tiny translation layer. To add a language, copy ``en.py``, translate the
values and register the module in ``_MODULES`` below."""

from __future__ import annotations

from . import en, it

_MODULES = {"en": en, "it": it}
LANGUAGES = {code: mod.NAME for code, mod in _MODULES.items()}
_current = "en"


def set_language(code: str) -> None:
    global _current
    _current = code if code in _MODULES else "en"


def current_language() -> str:
    return _current


def tr(key: str, **kw) -> str:
    text = _MODULES[_current].STRINGS.get(key)
    if text is None:
        text = en.STRINGS.get(key, key)
    if kw:
        try:
            return text.format(**kw)
        except (KeyError, IndexError):
            return text
    return text
