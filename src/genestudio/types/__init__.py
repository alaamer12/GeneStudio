"""Typing tiers for GeneStudio (see docs/architecture/language-architecture.md).

Three tiers, one-way dependencies:

- ``primitives`` - raw-type owners (aliases/NewTypes for unbranded values)
- ``brands``     - nominal wrappers; exactly one creation/validation point each
- ``shapes``     - frozen records / tagged unions built on primitives+brands

``domain`` consumes these; nothing here imports from ``domain``, ``services``,
``persistence``, or ``ui``.
"""
