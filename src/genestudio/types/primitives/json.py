"""Tier 1 - JSON container family.

Names the anonymous-bag shapes so ``dict[str, Any]`` never appears on a
public surface unnamed (a bare bag is a raw type in disguise). These are
the project's named opaque types for parameters, results and metadata.
"""

from __future__ import annotations

from typing import Any

# JSON-shaped dict (parameters, results, metadata, settings overrides).
JsonObject = dict[str, Any]

# JSON-shaped list (tags payloads, id lists crossing the wire).
JsonList = list[Any]

__all__ = ["JsonList", "JsonObject"]
