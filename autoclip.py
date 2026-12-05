#!/usr/bin/env python3
"""Backward-compatible entry point.

The implementation lives in the autoclip package; prefer
`python -m autoclip ...`. This shim keeps `python autoclip.py ...`
working for existing scripts.
"""

from autoclip.cli import main

if __name__ == "__main__":
    main()
