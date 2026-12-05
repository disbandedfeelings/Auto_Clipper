"""Smoke tests: package imports and pure-function behavior."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_package_imports():
    import autoclip
    from autoclip import cli, captions, render, scenes, audio, download
    from autoclip import facecam, util
    assert autoclip.__version__


def test_fmt_ass():
    from autoclip.captions import fmt_ass
    assert fmt_ass(0) == "0:00:00.00"
    assert fmt_ass(61.5) == "0:01:01.50"
    assert fmt_ass(3661.25) == "1:01:01.25"


def test_smooth():
    from autoclip.audio import smooth
    assert smooth([1, 1, 1]) == [1, 1, 1]
    out = smooth([0, 10, 0])
    assert out[1] == 10 / 3
