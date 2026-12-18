"""Tier boundary enforcement - direct-import rules (topology.md §8.3).

import-linter covers layering and leaf purity; this AST scan covers the
DIRECT-import rules it cannot express:

- ``ui`` must never import ``persistence``, ``algorithms`` or ``auth``
  directly - all access goes through ``services``.
- ``services`` must never import ``ui``.
- ``persistence`` must never import ``ui`` or ``services``.
- ``algorithms`` must stay pure: no ``ui``/``services``/``persistence``/
  ``auth``/``platform`` and no ``duckdb``/``customtkinter``/``sqlite3``.
- ``platform`` must stay zero-domain: no ``domain``/``services``/``ui``.
"""

from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src" / "genestudio"

# module prefix -> set of forbidden direct-import prefixes
DIRECT_FORBIDDEN = {
    "ui": {"persistence", "algorithms", "auth"},
    "services": {"ui"},
    "persistence": {"ui", "services"},
    "algorithms": {"ui", "services", "persistence", "auth", "platform"},
    "platform": {"domain", "services", "ui", "algorithms", "auth", "persistence"},
    "domain": {"ui", "services", "persistence", "algorithms", "auth", "platform"},
    "types": {"ui", "services", "persistence", "algorithms", "auth", "platform", "domain"},
    "auth": {"ui", "services", "persistence", "algorithms"},
}

# third-party/stdlib modules forbidden inside pure tiers
PURE_TIER_THIRD_PARTY = {
    "algorithms": {"duckdb", "customtkinter", "sqlite3", "tkinter"},
    "domain": {"duckdb", "customtkinter", "sqlite3", "tkinter"},
    "types": {"duckdb", "customtkinter", "sqlite3", "tkinter"},
}


def _module_prefix(path: Path) -> str | None:
    rel = path.relative_to(SRC)
    return rel.parts[0] if rel.parts else None


def _imported_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
            # `from genestudio import x` style
            if node.module == "genestudio" and node.level == 0:
                roots.update(alias.name for alias in node.names)
    return roots


def _genestudio_imports(path: Path) -> set[str]:
    """Return genestudio sub-package names imported by this file.

    Handles absolute (``import genestudio.x`` / ``from genestudio.x import y``)
    and relative (``from ...domain import y``) forms.
    """
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: set[str] = set()

    # package parts of the importing file, e.g. ['genestudio', 'ui', 'viewmodels']
    pkg_parts = ["genestudio", *path.relative_to(SRC).parent.parts]

    def tier_of(module_parts: list[str]) -> str | None:
        if module_parts and module_parts[0] == "genestudio" and len(module_parts) > 1:
            return module_parts[1]
        return None

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                tier = tier_of(alias.name.split("."))
                if tier:
                    found.add(tier)
        elif isinstance(node, ast.ImportFrom):
            level = node.level or 0
            if level:
                # resolve relative import against the file's package
                base = pkg_parts[: len(pkg_parts) - level + 1]
                mod_parts = base + (node.module.split(".") if node.module else [])
            elif node.module:
                mod_parts = node.module.split(".")
            else:
                continue
            tier = tier_of(mod_parts)
            if tier:
                found.add(tier)
            # `from genestudio import services` style
            if node.module == "genestudio":
                found.update(a.name for a in node.names)
    return found


def test_no_forbidden_direct_imports():
    violations: list[str] = []
    for path in SRC.rglob("*.py"):
        tier = _module_prefix(path)
        if tier is None or tier == "__pycache__":
            continue
        forbidden = DIRECT_FORBIDDEN.get(tier, set())
        imported = _genestudio_imports(path)
        for bad in sorted(imported & forbidden):
            violations.append(f"{path.relative_to(SRC)} imports genestudio.{bad}")
    assert not violations, "Tier boundary violations:\n" + "\n".join(violations)


def test_pure_tiers_have_no_io_dependencies():
    violations: list[str] = []
    for path in SRC.rglob("*.py"):
        tier = _module_prefix(path)
        if tier is None:
            continue
        banned = PURE_TIER_THIRD_PARTY.get(tier, set())
        if not banned:
            continue
        imported = _imported_roots(path)
        for bad in sorted(imported & banned):
            violations.append(f"{path.relative_to(SRC)} imports {bad}")
    assert not violations, "Pure-tier I/O violations:\n" + "\n".join(violations)
