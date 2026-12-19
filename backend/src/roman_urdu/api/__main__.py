"""Entry point: ``python -m roman_urdu.api``."""

from __future__ import annotations

from .server import main

if __name__ == "__main__":
    raise SystemExit(main())
