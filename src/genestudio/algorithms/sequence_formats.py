"""Sequence file format parsers/serializers (pure, string-in/string-out).

GenBank and CSV import/export live here so they stay I/O-free and
testable; file reading/writing stays in the service tier.

Records are ``(header, sequence)`` tuples matching the FASTA pipeline
shape; multi-field metadata is folded into the header with `` | ``
separators (same convention as NCBI FASTA headers).
"""

from __future__ import annotations

import csv
import io
import re
from typing import Any

_LOCUS_RE = re.compile(r"^LOCUS\s+(\S+)", re.IGNORECASE)
_ORIGIN_RE = re.compile(r"^ORIGIN", re.IGNORECASE)
_END_RE = re.compile(r"^//")


def parse_genbank(text: str) -> list[tuple[str, str]]:
    """Parse GenBank flat-file text into ``(header, sequence)`` tuples.

    Captures LOCUS id, DEFINITION and ORGANISM into the header; the
    ORIGIN sequence block is concatenated. Records are split on ``//``.
    Raises ValueError when no records or no sequence data is found.
    """
    records: list[tuple[str, str]] = []
    for block in re.split(r"\n//", text):
        block = block.strip("\n")
        if not block.strip():
            continue
        locus = _LOCUS_RE.search(block)
        if not locus:
            continue
        rec_id = locus.group(1)

        definition = _first_field(block, "DEFINITION")
        organism = _first_field(block, "ORGANISM")
        accession = _first_field(block, "ACCESSION")

        seq_parts: list[str] = []
        in_origin = False
        for line in block.splitlines():
            if _ORIGIN_RE.match(line.strip()):
                in_origin = True
                continue
            if in_origin:
                seq_parts.append(re.sub(r"[^A-Za-z]", "", line))
        sequence = "".join(seq_parts).upper()
        if not sequence:
            continue

        header_bits = [b for b in (accession or rec_id, definition, organism) if b]
        records.append((" | ".join(header_bits), sequence))

    if not records:
        raise ValueError("No GenBank records with sequence data found")
    return records


def _first_field(block: str, field: str) -> str:
    """Return the first ``FIELD ...`` line's text (GenBank fields may wrap)."""
    m = re.search(rf"^{field}\s+(.*)$", block, re.IGNORECASE | re.MULTILINE)
    return m.group(1).strip() if m else ""


def parse_csv(text: str) -> list[tuple[str, str]]:
    """Parse CSV text into ``(header, sequence)`` tuples.

    Requires a sequence column (``sequence``/``seq``) and uses the first
    of ``header``/``name``/``id``/``accession`` as the record header.
    Extra columns are folded into the header as ``key=value`` pairs.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ValueError("CSV file has no header row")
    fields = [f.strip().lower() for f in reader.fieldnames]
    seq_col = next((f for f in fields
                    if f in {"sequence", "seq", "bases", "dna"}), None)
    if seq_col is None:
        raise ValueError(
            "CSV must contain a sequence column "
            "(sequence|seq|bases|dna)"
        )
    header_col = next((f for f in fields
                       if f in {"header", "name", "id", "accession", "title"}),
                      None)
    meta_cols = [f for f in fields
                 if f not in {seq_col, header_col, "notes", "description"}]

    records: list[tuple[str, str]] = []
    for raw_row in reader:
        # DictReader preserves header casing/whitespace; normalize keys so
        # column detection above matches the row lookup below.
        row = {str(k).strip().lower(): v for k, v in raw_row.items()}
        seq = re.sub(r"\s+", "", row.get(seq_col) or "")
        if not seq:
            continue
        name = (row.get(header_col) or "").strip() if header_col else ""
        meta = " ".join(
            f"{k}={row[k].strip()}" for k in meta_cols
            if row.get(k) and str(row[k]).strip()
        )
        header = " | ".join(b for b in (name, meta) if b) or f"record_{len(records)+1}"
        records.append((header, seq.upper()))

    if not records:
        raise ValueError("No sequences found in CSV")
    return records


def to_genbank(records: list[dict[str, Any]]) -> str:
    """Serialize records to GenBank flat-file text.

    Each record needs ``header`` and ``sequence``; optional ``notes`` is
    emitted as a COMMENT line. Sequence is wrapped at 60 chars per ORIGIN
    line with 10 columns per row.
    """
    out: list[str] = []
    for i, rec in enumerate(records, 1):
        header = (rec.get("header") or f"sequence_{i}").replace("\n", " ")
        seq = re.sub(r"\s+", "", str(rec.get("sequence") or "")).upper()
        name = header.split("|")[0].strip() or f"seq{i}"
        out.append(f"LOCUS       {name[:16]:<16} {len(seq):>11} bp    DNA     linear")
        out.append(f"DEFINITION  {header}")
        notes = rec.get("notes")
        if notes:
            out.append(f"COMMENT     {notes}")
        out.append("ORIGIN      ")
        for start in range(0, len(seq), 60):
            chunk = seq[start:start + 60]
            grouped = " ".join(chunk[j:j + 10] for j in range(0, len(chunk), 10))
            out.append(f"{start + 1:>9} {grouped}")
        out.append("//")
        out.append("")
    return "\n".join(out)
