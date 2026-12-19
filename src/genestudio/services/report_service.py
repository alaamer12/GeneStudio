"""Report service - generates, stores, and lists analysis reports.

Templates render real repository data into Markdown / HTML / PDF files
under the app data dir, record a row in ``reports`` (account-scoped), and
notify the account on completion.
"""

from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any, ClassVar

from genestudio.persistence.repositories.analysis_repository import AnalysisRepository
from genestudio.persistence.repositories.project_repository import ProjectRepository
from genestudio.persistence.repositories.report_repository import ReportRepository
from genestudio.persistence.repositories.sequence_repository import SequenceRepository
from genestudio.platform.logger import get_logger
from genestudio.platform.platform_dirs import get_app_data_dir
from genestudio.services.session import get_session
from genestudio.types.brands import AccountId, ProjectId

REPORT_FORMATS = ("html", "md", "pdf")


class ReportService:
    """Generate reports from templates over live repository data."""

    TEMPLATES: ClassVar[dict[str, str]] = {
        "analysis_summary": "Analysis Summary",
        "quality": "Quality Report",
        "custom": "Custom Report",
    }

    def __init__(self, account_id: AccountId | None = None) -> None:
        self._account_id = account_id
        self._logger = get_logger("ReportService")

    # -- scope helpers ------------------------------------------------------

    @property
    def _scope_id(self) -> AccountId | None:
        return self._account_id if self._account_id is not None else get_session().account_id

    def _repos(self) -> Any:
        aid = self._scope_id
        return (
            ReportRepository(aid),
            ProjectRepository(aid),
            SequenceRepository(aid),
            AnalysisRepository(aid),
        )

    def _reports_dir(self) -> Path:
        d = get_app_data_dir() / "reports"
        d.mkdir(parents=True, exist_ok=True)
        return d

    # -- data gathering -----------------------------------------------------

    def _collect(self, project_id: ProjectId | None = None) -> dict[str, Any]:
        _report_repo, project_repo, seq_repo, analysis_repo = self._repos()
        projects = project_repo.list({"limit": 500})
        sequences = seq_repo.list({"limit": 500})
        analyses = analysis_repo.list({"limit": 500})
        if project_id is not None:
            sequences = [s for s in sequences if s.project_id == project_id]
            analyses = [a for a in analyses if a.project_id == project_id]
            projects = [p for p in projects if p.id == project_id]
        return {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "account_id": self._scope_id,
            "projects": projects,
            "sequences": sequences,
            "analyses": analyses,
        }

    # -- rendering ----------------------------------------------------------

    def _render_markdown(self, title: str, template: str, data: dict[str, Any]) -> str:
        lines = [f"# {title}", "", f"_Generated {data['generated_at']}_", ""]
        projects, sequences, analyses = data["projects"], data["sequences"], data["analyses"]
        lines += [
            "## Overview",
            "",
            f"- Projects: {len(projects)}",
            f"- Sequences: {len(sequences)}",
            f"- Analyses: {len(analyses)}",
            "",
        ]
        if template == "quality":
            lines += ["## Sequence Quality", "", "| Header | Type | Length | GC% |", "|---|---|---|---|"]
            for s in sequences[:200]:
                lines.append(f"| {s.header} | {s.sequence_type} | {s.length} | {s.gc_percentage:.1f} |")
        elif template == "analysis_summary":
            lines += ["## Analyses", "", "| Type | Status | Time (s) |", "|---|---|---|"]
            for a in analyses[:200]:
                lines.append(f"| {a.analysis_type} | {a.status} | {a.execution_time:.2f} |")
        else:  # custom: dump everything
            lines += ["## Projects", ""]
            for p in projects[:100]:
                lines.append(f"- **{p.name}** ({p.type}) - {p.description}")
            lines += ["", "## Sequences", ""]
            for s in sequences[:200]:
                lines.append(f"- {s.header} ({s.sequence_type}, {s.length} bp, GC {s.gc_percentage:.1f}%)")
            lines += ["", "## Analyses", ""]
            for a in analyses[:200]:
                lines.append(f"- {a.analysis_type}: {a.status} ({json.dumps(a.results)[:200]})")
        return "\n".join(lines) + "\n"

    def _render_html(self, title: str, template: str, data: dict[str, Any]) -> str:
        md = self._render_markdown(title, template, data)
        # Minimal markdown -> HTML for the supported subset
        body = []
        header_pending = True
        for line in md.splitlines():
            esc = html.escape(line)
            if esc.startswith("# "):
                body.append(f"<h1>{esc[2:]}</h1>")
            elif esc.startswith("## "):
                body.append(f"<h2>{esc[3:]}</h2>")
            elif esc.startswith("|"):
                if "---" in esc:
                    continue
                tag = "th" if header_pending else "td"
                body.append(
                    "<tr>" + "".join(
                        f"<{tag}>{html.escape(c.strip())}</{tag}>"
                        for c in esc.strip("|").split("|")
                    ) + "</tr>"
                )
                header_pending = False
            elif esc.startswith("- "):
                body.append(f"<li>{esc[2:]}</li>")
                header_pending = True
            elif esc.startswith("_") and esc.endswith("_"):
                body.append(f"<p><em>{esc[1:-1]}</em></p>")
                header_pending = True
            elif esc.strip():
                body.append(f"<p>{esc}</p>")
                header_pending = True
        return (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            f"<title>{html.escape(title)}</title>"
            "<style>body{font-family:Segoe UI,Arial,sans-serif;max-width:900px;"
            "margin:2em auto;color:#222}table{border-collapse:collapse}"
            "td,th{border:1px solid #ccc;padding:4px 10px}"
            "h1{border-bottom:2px solid #3B8ED0}</style></head><body>"
            + "\n".join(body) + "</body></html>"
        )

    def _render_pdf(self, title: str, template: str, data: dict[str, Any]) -> bytes:
        from io import BytesIO

        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

        buf = BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
                                leftMargin=2 * cm, rightMargin=2 * cm,
                                topMargin=2 * cm, bottomMargin=2 * cm)
        story = [Paragraph(title, _pdf_style("Title")),
                 Paragraph(f"Generated {data['generated_at']}", _pdf_style("Italic")),
                 Spacer(1, 0.5 * cm)]
        projects, sequences, analyses = data["projects"], data["sequences"], data["analyses"]
        story.append(Paragraph("Overview", _pdf_style("Heading2")))
        story.append(Paragraph(
            f"Projects: {len(projects)} | Sequences: {len(sequences)} | "
            f"Analyses: {len(analyses)}", _pdf_style("BodyText")))
        story.append(Spacer(1, 0.4 * cm))

        if template == "quality" and sequences:
            rows = [["Header", "Type", "Length", "GC%"]]
            rows += [[s.header[:40], s.sequence_type, str(s.length),
                      f"{s.gc_percentage:.1f}"] for s in sequences[:100]]
            story.append(Paragraph("Sequence Quality", _pdf_style("Heading2")))
            story.append(Table(rows, repeatRows=1))
        elif template == "analysis_summary" and analyses:
            rows = [["Type", "Status", "Time (s)"]]
            rows += [[a.analysis_type, a.status, f"{a.execution_time:.2f}"]
                     for a in analyses[:100]]
            story.append(Paragraph("Analyses", _pdf_style("Heading2")))
            story.append(Table(rows, repeatRows=1))
        else:
            story.append(Paragraph("Projects", _pdf_style("Heading2")))
            for p in projects[:50]:
                story.append(Paragraph(f"- {p.name} ({p.type})", _pdf_style("BodyText")))
            story.append(Paragraph("Sequences", _pdf_style("Heading2")))
            for s in sequences[:100]:
                story.append(Paragraph(
                    f"- {s.header} ({s.sequence_type}, {s.length} bp)",
                    _pdf_style("BodyText")))
        doc.build(story)
        return buf.getvalue()

    # -- public API ---------------------------------------------------------

    def list_templates(self) -> dict[str, str]:
        return dict(self.TEMPLATES)

    def list_reports(self, limit: int = 100) -> list[dict[str, Any]]:
        repo, *_ = self._repos()
        rows: list[dict[str, Any]] = repo.list({"limit": limit})
        return rows

    def generate_report(self, template: str, fmt: str = "html",
                        project_id: ProjectId | None = None,
                        title: str | None = None) -> dict[str, Any]:
        """Generate a report file and record it. Returns the row + path."""
        if template not in self.TEMPLATES:
            raise ValueError(f"unknown report template {template!r}")
        if fmt not in REPORT_FORMATS:
            raise ValueError(f"unsupported report format {fmt!r}")

        title = title or f"{self.TEMPLATES[template]} - {datetime.now():%Y-%m-%d %H:%M}"
        data = self._collect(project_id)

        if fmt == "pdf":
            content: Any = self._render_pdf(title, template, data)
            ext = "pdf"
        elif fmt == "md":
            content = self._render_markdown(title, template, data)
            ext = "md"
        else:
            content = self._render_html(title, template, data)
            ext = "html"

        safe = "".join(c if c.isalnum() or c in "-_ " else "_" for c in title)[:60]
        path = self._reports_dir() / f"{safe}_{datetime.now():%Y%m%d_%H%M%S}.{ext}"
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

        repo, *_ = self._repos()
        row = repo.create({
            "account_id": self._scope_id,
            "title": title,
            "project_id": project_id,
            "file_path": str(path),
            "format": fmt,
        })
        self._logger.info("report.generated id=%s path=%s", row["id"], path)
        self._notify(f"Report generated: {title}", str(path), "success")
        return {**row, "file_path": str(path)}

    def delete_report(self, report_id: int) -> bool:
        repo, *_ = self._repos()
        row = repo.get_by_id(report_id)
        if row and row.get("file_path"):
            try:
                Path(row["file_path"]).unlink(missing_ok=True)
            except OSError as e:
                self._logger.warning("report file delete failed: %s", e)
        deleted: bool = repo.delete(report_id)
        return deleted

    def open_report(self, report_id: int) -> bool:
        import os

        repo, *_ = self._repos()
        row = repo.get_by_id(report_id)
        if not row or not row.get("file_path"):
            return False
        path = Path(row["file_path"])
        if not path.exists():
            return False
        os.startfile(path)
        return True

    def _notify(self, title: str, body: str, kind: str) -> None:
        try:
            from genestudio.services.notification_service import NotificationService

            NotificationService(self._scope_id).notify(title, body, kind)
        except Exception as e:
            self._logger.warning("report notification failed: %s", e)


_pdf_styles: dict[str, Any] = {}


def _pdf_style(name: str) -> Any:
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet

    if not _pdf_styles:
        base = getSampleStyleSheet()
        _pdf_styles.update({k: base[k] for k in ("Title", "Heading2", "BodyText")})
        _pdf_styles["Italic"] = ParagraphStyle("Italic", parent=base["Normal"], fontSize=9)
    return _pdf_styles[name]
