"""Translation strings must render in the HA frontend."""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

COMPONENT = Path(__file__).parent.parent / "custom_components" / "fingerprinted"


def _strings(node, path=""):
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _strings(value, f"{path}.{key}")
    elif isinstance(node, str):
        yield path, node


def test_no_tags_in_strings() -> None:
    """The frontend parses `<x>` as a tag (UNCLOSED_TAG error)."""
    strings = json.loads((COMPONENT / "strings.json").read_text())
    bad = [p for p, s in _strings(strings) if re.search(r"<[A-Za-z/]", s)]
    assert not bad, bad


def test_translation_matches_strings() -> None:
    """translations/en.json is a copy of strings.json."""
    assert json.loads((COMPONENT / "strings.json").read_text()) == json.loads(
        (COMPONENT / "translations" / "en.json").read_text()
    )


PLACEHOLDER = re.compile(r"\{(\w+)\}")
LANGUAGES = sorted(
    p.stem for p in (COMPONENT / "translations").glob("*.json") if p.stem != "en"
)


def _flat(path: Path) -> dict[str, str]:
    return dict(_strings(json.loads(path.read_text())))


def test_languages_present() -> None:
    """French and German ship with the integration."""
    assert {"fr", "de"} <= set(LANGUAGES)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_translation_complete(lang: str) -> None:
    """Same keys as English, same placeholders, no tags, nothing left empty."""
    english = _flat(COMPONENT / "strings.json")
    other = _flat(COMPONENT / "translations" / f"{lang}.json")
    assert set(other) == set(english), set(other) ^ set(english)
    for key, text in english.items():
        assert set(PLACEHOLDER.findall(other[key])) == set(PLACEHOLDER.findall(text)), (
            key
        )
        assert other[key].strip(), key
        assert not re.search(r"<[A-Za-z/]", other[key]), key
