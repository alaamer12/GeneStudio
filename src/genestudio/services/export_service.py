"""Export service - writes sequences/analyses/projects to files.

Supports FASTA / CSV / JSON / XLSX output, records each export in the
account-scoped ``exports`` table, and posts a completion notification.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

from genestudio.persistence.repositories.analysis_repository import AnalysisRepository
from genestudio.persistence.repositories.export_repository import ExportRepository
from genestudio.persistence.repositories.project_repository import ProjectRepository
from genestudio.persistence.repositories.sequence_repository import SequenceRepository
from genestudio.platform.logger import get_logger
from genestudio.platform.platform_dirs import get_app_data_dir
from genestudio.services.session import get_session
from genestudio.types.brands import AccountId, ProjectId, SequenceId

EXPORT_FORMATS = ("fasta", "csv", "json", "xlsx", "genbank")
EXPORT_KINDS = ("sequences", "analyses", "project")


class ExportService:
    """Export domain data to user files."""

    def __init__(self, account_id: AccountId | None = None) -> None:
        self._account_id = account_id
        self._logger = get_logger("ExportService")

    @property
    def _scope_id(self) -> AccountId | None:
        return self._account_id if self._account_id is not None else get_session().account_id

    def _repos(self) -> Any:
        aid = self._scope_id
        return (
            ExportRepository(aid),
            ProjectRepository(aid),
            SequenceRepository(aid),
            AnalysisRepository(aid),
        )

    def exports_dir(self) -> Path:
        d = get_app_data_dir() / "exports"
        d.mkdir(parents=True, exist_ok=True)
        return d

    # -- data collection ----------------------------------------------------

    def _collect(self, kind: str, source_id: ProjectId | SequenceId | None) -> tuple[list[dict[str, Any]], str]:
        """Return (rows, suggested_basename)."""
        _exp, project_repo, seq_repo, analysis_repo = self._repos()
        if kind == "sequences":
            seqs = seq_repo.list({"limit": 10000})
            if source_id is not None:
                seqs = [s for s in seqs if s.project_id == source_id]
            rows = [{
                "header": s.header,
                "sequence": s.sequence or "",
                "type": s.sequence_type,
                "length": s.length,
                "gc_percentage": round(s.gc_percentage, 2),
                "project_id": s.project_id,
                "notes": s.notes,
            } for s in seqs]
            return rows, "sequences"
        if kind == "analyses":
            analyses = analysis_repo.list({"limit": 10000})
            if source_id is not None:
                analyses = [a for a in analyses if a.project_id == source_id]
            rows = [{
                "id": a.id,
                "project_id": a.project_id,
                "sequence_id": a.sequence_id,
                "analysis_type": a.analysis_type,
                "status": a.status,
                "execution_time": a.execution_time,
                "results": a.results,
                "created_date": a.created_date.isoformat() if a.created_date else None,
            } for a in analyses]
            return rows, "analyses"
        if kind == "project" and source_id is not None:
            project = project_repo.get_by_id(source_id)
            if project is None:
                raise ValueError(f"project {source_id} not found")
            seqs = [s for s in seq_repo.list({"limit": 10000})
                    if s.project_id == source_id]
            analyses = [a for a in analysis_repo.list({"limit": 10000})
                        if a.project_id == source_id]
            rows = [{
                "project": {"id": project.id, "name": project.name,
                            "type": project.type, "description": project.description},
                "sequences": [{
                    "header": s.header, "sequence": s.sequence or "",
                    "type": s.sequence_type, "length": s.length,
                    "gc_percentage": round(s.gc_percentage, 2),
                } for s in seqs],
                "analyses": [{
                    "analysis_type": a.analysis_type, "status": a.status,
                    "execution_time": a.execution_time, "results": a.results,
                } for a in analyses],
            }]
            return rows, f"project_{project.name}"
        raise ValueError(f"unsupported export kind {kind!r}")

    # -- writers ------------------------------------------------------------

    @staticmethod
    def _write_fasta(rows: list[dict[str, Any]], meta: bool) -> bytes:
        out = io.StringIO()
        for r in rows:
            header = r.get("header") or f"sequence_{r.get('id', '')}"
            if meta:
                header += (f"|type={r.get('type', '')}"
                           f"|length={r.get('length', '')}"
                           f"|gc={r.get('gc_percentage', '')}")
            out.write(f">{header}\n")
            seq = r.get("sequence", "")
            for i in range(0, len(seq), 60):
                out.write(seq[i:i + 60] + "\n")
        return out.getvalue().encode("utf-8")

    @staticmethod
    def _write_csv(rows: list[dict[str, Any]]) -> bytes:
        if not rows:
            return b""
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()),
                                extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            flat = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v)
                    for k, v in r.items()}
            writer.writerow(flat)
        return buf.getvalue().encode("utf-8")

    @staticmethod
    def _write_json(rows: list[dict[str, Any]]) -> bytes:
        return json.dumps(rows, indent=2, default=str).encode("utf-8")

    @staticmethod
    def _write_xlsx(rows: list[dict[str, Any]]) -> bytes:
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.title = "Export"
        if rows:
            headers = list(rows[0].keys())
            ws.append(headers)
            for r in rows:
                ws.append([
                    json.dumps(v) if isinstance(v, (dict, list)) else v
                    for v in r.values()
                ])
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    # -- public API ---------------------------------------------------------

    def export(self, kind: str, fmt: str = "fasta",
               source_id: ProjectId | SequenceId | None = None,
               include_metadata: bool = True,
               output_dir: str | Path | None = None) -> dict[str, Any]:
        """Run an export; returns {path, kind, format, rows}."""
        if kind not in EXPORT_KINDS:
            raise ValueError(f"unsupported export kind {kind!r}")
        if fmt not in EXPORT_FORMATS:
            raise ValueError(f"unsupported export format {fmt!r}")
        if fmt in ("fasta", "genbank") and kind != "sequences":
            raise ValueError(f"{fmt.upper()} export requires kind='sequences'")

        rows, basename = self._collect(kind, source_id)
        if not rows:
            raise ValueError("nothing to export - no matching data")

        if fmt == "fasta":
            content = self._write_fasta(rows, include_metadata)
        elif fmt == "genbank":
            from genestudio.algorithms.sequence_formats import to_genbank
            content = to_genbank(rows).encode("utf-8")
        elif fmt == "csv":
            content = self._write_csv(rows)
        elif fmt == "json":
            content = self._write_json(rows)
        else:
            content = self._write_xlsx(rows)

        out_dir = Path(output_dir) if output_dir else self.exports_dir()
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{basename}_{kind}.{fmt}"
        path.write_bytes(content)

        params = json.dumps({
            "kind": kind, "format": fmt, "source_id": source_id,
            "include_metadata": include_metadata, "rows": len(rows),
        })
        repo, *_ = self._repos()
        row = repo.create({
            "account_id": self._scope_id,
            "kind": f"{kind}:{fmt}",
            "file_path": str(path),
            "params": params,
        })
        self._logger.info("export.done id=%s path=%s rows=%d",
                          row["id"], path, len(rows))
        self._notify(f"Export complete: {kind} -> {fmt}", str(path), "success")
        return {"id": row["id"], "path": str(path), "kind": kind,
                "format": fmt, "rows": len(rows)}

    def list_exports(self, limit: int = 50) -> list[dict[str, Any]]:
        repo, *_ = self._repos()
        rows: list[dict[str, Any]] = repo.list({"limit": limit})
        return rows

    def open_export(self, export_id: int) -> bool:
        """Reveal the exported file's folder in the OS file manager."""
        import os
        import subprocess

        repo, *_ = self._repos()
        row = repo.get_by_id(export_id)
        if not row or not row.get("file_path"):
            return False
        target = Path(row["file_path"])
        if not target.exists():
            return False
        if os.name == "nt":
            subprocess.Popen(["explorer", "/select,", str(target)])
        else:
            os.startfile(target.parent)
        return True

    def _notify(self, title: str, body: str, kind: str) -> None:
        try:
            from genestudio.services.notification_service import NotificationService

            NotificationService(self._scope_id).notify(title, body, kind)
        except Exception as e:
            self._logger.warning("export notification failed: %s", e)
