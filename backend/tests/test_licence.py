"""AGPL code stays under extractors/iam_agpl/ and is off unless ENABLE_IAM_AGPL=true."""

import re
from pathlib import Path

import pytest

PKG = Path(__file__).parents[1] / "swaramath"
AGPL_IMPORT = re.compile(
    r"^\s*(import|from)\s+(essentia|compiam)\b|[\"'](essentia|compiam)[\".']", re.M
)


def test_no_agpl_import_outside_plugin_dir():
    leaks = [
        p
        for p in PKG.rglob("*.py")
        if "iam_agpl" not in p.parts and AGPL_IMPORT.search(p.read_text())
    ]
    assert leaks == []


def test_plugins_refuse_without_flag(monkeypatch, tmp_path):
    from swaramath.extractors.iam_agpl import compiam_melody, essentia_tonic

    monkeypatch.delenv("ENABLE_IAM_AGPL", raising=False)
    with pytest.raises(RuntimeError, match="ENABLE_IAM_AGPL"):
        essentia_tonic.estimate([0.0] * 10)
    with pytest.raises(RuntimeError, match="ENABLE_IAM_AGPL"):
        compiam_melody.track(tmp_path / "x.wav")
