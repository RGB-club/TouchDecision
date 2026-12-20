"""The committed .tox belongs to the committed sources."""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))

import check_release  # noqa: E402


def test_releasable():
    assert check_release.problems() == []


def test_wrong_tag():
    assert any("the tag is v9.9.9" in p for p in check_release.problems("v9.9.9"))
