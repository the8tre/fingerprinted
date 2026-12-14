"""Translation strings must render in the HA frontend."""

from __future__ import annotations

import json
from pathlib import Path
import re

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
