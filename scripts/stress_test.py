"""Stress/benchmark harness for GeneStudio Pro NFRs.

Covers the spec's performance requirements empirically:
- NFR-11 / R5: 50MB+ multi-FASTA import (streaming path), peak RSS, wall time
- NFR-5: 10k-sequence library memory + query latency
- Search: index build + query latency at scale
- Edge cases: malformed/empty/huge/unicode inputs
- Export: CSV export of a large library

Run: .venv/Scripts/python scripts/stress_test.py [--quick]
"""

from __future__ import annotations

import argparse
import os
import random
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

BASES = "ACGT"
rng = random.Random(42)


def rss_mb() -> float:
    import psutil
    return psutil.Process().memory_info().rss / (1024 * 1024)


class PeakRss:
    def __init__(self, interval: float = 0.05):
        self.peak = rss_mb()
        self._stop = False
        self._thread = None
        self.interval = interval

    def __enter__(self):
        import threading
        def poll():
            while not self._stop:
                self.peak = max(self.peak, rss_mb())
                time.sleep(self.interval)
        self._thread = threading.Thread(target=poll, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._stop = True
        if self._thread:
            self._thread.join(timeout=2)
        self.peak = max(self.peak, rss_mb())
        return False


def rand_seq(length: int) -> str:
    return "".join(rng.choice(BASES) for _ in range(length))


def write_fasta(path: Path, n_seqs: int, min_len: int, max_len: int) -> int:
    """Write a multi-FASTA; returns file size in bytes."""
    total = 0
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for i in range(n_seqs):
            seq = rand_seq(rng.randint(min_len, max_len))
            header = f">seq_{i:06d} description with some words {i}"
            fh.write(header + "\n")
            # wrap at 60 cols like real-world FASTA
            for j in range(0, len(seq), 60):
                fh.write(seq[j:j + 60] + "\n")
            total += len(header) + len(seq) + len(seq) // 60 * 2
    return path.stat().st_size


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = min(len(s) - 1, int(len(s) * p / 100))
    return s[k]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="smaller sizes for a fast pass")
    args = ap.parse_args()

    workdir = Path(tempfile.mkdtemp(prefix="genestudio_stress_"))
    os.chdir(workdir)  # keep data/search_indices CWD-relative writes inside temp
    fasta_dir = workdir / "fasta"
    fasta_dir.mkdir()

    # --- isolate DuckDB -----------------------------------------------------
    import genestudio.platform.platform_dirs as pd
    db_dir = workdir / "db"
    db_dir.mkdir()
    pd.get_database_dir = lambda *a, **k: db_dir  # type: ignore[assignment]

    from genestudio.persistence.db_manager import DatabaseManager
    if DatabaseManager._instance is not None:
        DatabaseManager.shutdown_if_initialized()
    DatabaseManager._instance = None

    from genestudio.persistence.repositories.auth_repository import AuthRepository
    from genestudio.services.account_service import AccountService
    from genestudio.services.export_service import ExportService
    from genestudio.services.project_service import ProjectService
    from genestudio.services.search_service import SearchService
    from genestudio.services.sequence_service import SequenceService
    from genestudio.services.session import SessionContext

    session = SessionContext()
    acct = AccountService(repository=AuthRepository(), session=session)
    ok, res = acct.sign_up("stress_user", "password123", "Stress User")
    assert ok, res
    account_id = session.account_id

    ps = ProjectService(account_id)
    ss = SequenceService(account_id)
    es = ExportService(account_id)

    ok, proj = ps.create_project("Stress Project")
    assert ok, proj
    project_id = proj.id
    assert project_id is not None

    results: list[tuple[str, str, float, str]] = []

    def report(name: str, seconds: float, detail: str) -> None:
        results.append((name, f"{seconds:.2f}s", seconds, detail))
        print(f"[stress] {name:<38} {seconds:8.2f}s  {detail}", flush=True)

    # ================= Phase A: FASTA import scaling =======================
    sizes = [(200, 500, 2000, "~1MB"), (2000, 500, 5000, "~10MB"), (10000, 500, 5000, "~50MB")]
    if args.quick:
        sizes = sizes[:1]

    for n, lo, hi, label in sizes:
        fasta = fasta_dir / f"lib_{n}.fasta"
        t0 = time.perf_counter()
        fsize = write_fasta(fasta, n, lo, hi)
        gen_t = time.perf_counter() - t0

        rss_before = rss_mb()
        tracemalloc.start()
        t0 = time.perf_counter()
        with PeakRss() as peak:
            ok, result = ss.import_fasta_file(str(fasta), project_id)
        elapsed = time.perf_counter() - t0
        _, py_peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        if not ok:
            report(f"import {label} ({fsize/1e6:.1f}MB)", elapsed, f"FAILED: {result}")
            continue
        n_imported = len(result)
        detail = (f"{fsize/1e6:.1f}MB file, gen={gen_t:.1f}s, "
                  f"rss {rss_before:.0f}->{rss_mb():.0f}MB (peak {peak.peak:.0f}), "
                  f"py-alloc peak {py_peak/1e6:.0f}MB, imported={n_imported}")
        report(f"import {label} ({fsize/1e6:.1f}MB)", elapsed, detail)

    # ================= Phase B: library queries =============================
    t0 = time.perf_counter()
    ok, seqs = ss.get_sequences_by_project(project_id)
    list_t = time.perf_counter() - t0
    n_lib = len(seqs) if ok and isinstance(seqs, list) else 0
    report("list_sequences (full library)", list_t, f"n={n_lib}")

    # paged access if supported
    try:
        t0 = time.perf_counter()
        ok, _page = ss.list_sequences(project_id=project_id, page=1, page_size=100)
        page_t = time.perf_counter() - t0
        report("list_sequences page 1 (100)", page_t, f"ok={ok}")
    except TypeError:
        pass

    # ================= Phase C: search ======================================
    search = SearchService(account_id)
    # measure per-sequence index update cost implied by import + bulk index build
    items = [
        {"id": str(getattr(s, "id", i)), "header": getattr(s, "header", ""),
         "sequence": getattr(s, "sequence", ""), "type": "sequence"}
        for i, s in enumerate(seqs[:2000] if isinstance(seqs, list) else [])
    ]
    if items:
        t0 = time.perf_counter()
        search.search_engine.build_index("sequence", items)
        build_t = time.perf_counter() - t0
        report(f"search index build ({len(items)} docs)", build_t, "")

        lat = []
        for q in ["seq_000100", "ACGTACGT", "description words 500", "zzzznomatch"] * 25:
            t0 = time.perf_counter()
            search.search(q, limit=20)
            lat.append(time.perf_counter() - t0)
        report("search queries x100", sum(lat),
               f"p50={percentile(lat,50)*1000:.1f}ms p95={percentile(lat,95)*1000:.1f}ms "
               f"max={max(lat)*1000:.1f}ms")

    # ================= Phase D: analysis on large sequence ================
    big = None
    if isinstance(seqs, list) and seqs:
        big = max(seqs, key=lambda s: len(getattr(s, "sequence", "")))
    if big is not None:
        t0 = time.perf_counter()
        ok, _stats = ss.get_sequence_statistics(big.id)
        st_t = time.perf_counter() - t0
        report("sequence statistics (largest seq)", st_t,
               f"len={len(big.sequence)} ok={ok}")

    # ================= Phase E: export ======================================
    t0 = time.perf_counter()
    out_dir = workdir / "exports"
    out_dir.mkdir(exist_ok=True)
    result = es.export("sequences", "csv", source_id=project_id, output_dir=str(out_dir))
    exp_t = time.perf_counter() - t0
    size = Path(result["path"]).stat().st_size if result.get("path") else 0
    report("export sequences->CSV", exp_t,
           f"rows={result.get('rows')} size={size/1e6:.1f}MB")

    # ================= Phase F: edge cases =================================
    edge_dir = workdir / "edge"
    edge_dir.mkdir()
    cases = {
        "empty.fasta": b"",
        "header_only.fasta": b">only_a_header\n",
        "no_header.fasta": b"ATGCATGCATGC\n",
        "crlf.fasta": b">crlf_seq\r\nACGTACGT\r\nACGT\r\n",
        "unicode.fasta": ">seq_λ_description_é\nACGTACGTACGT\n".encode(),
        "blank_lines.fasta": b">blanks\n\nACGT\n\nACGT\n\n",
        "huge_single.fasta": None,  # generated below
        "no_extension": b">noext\nACGTACGT\n",
        "uppercase_ext.FASTA": b">upper\nACGTACGT\n",
    }
    huge = edge_dir / "huge_single.fasta"
    with open(huge, "wb") as fh:
        fh.write(b">huge_one_record\n")
        chunk = rand_seq(100000).encode()
        for _ in range(50):  # ~5MB single sequence
            fh.write(chunk + b"\n")
    cases["huge_single.fasta"] = None

    for name, content in cases.items():
        p = edge_dir / name
        if content is not None:
            p.write_bytes(content)
        else:
            p = huge
        t0 = time.perf_counter()
        try:
            ok, res = ss.import_fasta_file(str(p), project_id)
            dt = time.perf_counter() - t0
            if ok and isinstance(res, list):
                outcomes = f"OK n={len(res)}"
            else:
                outcomes = f"reject: {str(res)[:80]}"
        except Exception as e:
            dt = time.perf_counter() - t0
            outcomes = f"EXC {type(e).__name__}: {e}"
        report(f"edge: {name}", dt, outcomes)

    # ================= summary =============================================
    print("\n===== STRESS SUMMARY =====")
    for name, tstr, secs, detail in results:
        flag = ""
        if "import" in name and "50MB" in name and secs > 300:
            flag = "  <-- SLOW (>5min)"
        print(f"{name:<42} {tstr:>10}  {detail}{flag}")
    print(f"\nworkdir: {workdir}")
    print(f"final RSS: {rss_mb():.0f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
