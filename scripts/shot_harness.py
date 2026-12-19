"""Screenshot harness - drives GeneStudio Pro through every page for README captures.

Runs under the project venv. Redirects ALL app data (DB, config, logs, window
state) into a throwaway directory so the user's real profile is never touched,
seeds a demo account + projects + sequences, then steps the main window through
every registered page. Each settled state is captured with PIL.ImageGrab on
the window's client area (PrintWindow mis-renders CustomTkinter's themed
drawing, so screen capture is the faithful path).

Usage: .venv/Scripts/python scripts/shot_harness.py <temp_data_dir> <out_dir>
"""

import contextlib
import random
import sys
from pathlib import Path

DATA_DIR = Path(sys.argv[1])
OUT_DIR = Path(sys.argv[2])
DATA_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Redirect platformdirs BEFORE any app module resolves a path. Every helper in
# platform_dirs calls the module-global ``user_data_dir`` lazily, so patching
# the attribute here covers DB, config, logs and window state.
import genestudio.platform.platform_dirs as _pd  # noqa: E402

_pd.user_data_dir = lambda *a, **k: str(DATA_DIR)

import customtkinter as ctk  # noqa: E402
from PIL import ImageGrab  # noqa: E402

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

from genestudio.services.account_service import AccountService  # noqa: E402
from genestudio.services.project_service import ProjectService  # noqa: E402
from genestudio.services.sequence_service import SequenceService  # noqa: E402
from genestudio.services.session import get_session  # noqa: E402
from genestudio.ui.shell.main_window import MainWindowPro  # noqa: E402

PAGES = [
    "dashboard",
    "projects",
    "workspace",
    "sequence_management",
    "analysis",
    "pattern_matching",
    "visualization",
    "graph_analysis",
    "reports",
    "export",
    "settings",
    "help",
]

# Realistic demo sequences (ATCGN alphabet per sequence validation).
_GFP_FRAGMENT = (
    "ATGGTGAGCAAGGGCGAGGAGCTGTTCACCGGGGTGGTGCCCATCCTGGTCGAGCTGGACGGCGACGTAAACGGCCACAAGTTC"
    "TCCGTCTGGAGCACGACGCCCTCGTGGCCAAGCAGCTGTCCATGAAGCTGCACGTCAACTTCAAGTCCGCCGCCAAGAGCAAG"
    "CTGGAGGCCCGTCAGATGCCCGTCTACTTCAAGGACGACGGCAACTACAAGACCCGCGCCGAGGTGAAGTTCGACGCCGCCGC"
    "GGTGGTGACCGTGACCCAGGACGGCTTCCTGAAGCTGAAGCTGCGCGGCGTGAAGTTCGGCCGCCGCTGGGTGTTCAGCCAG"
    "CTGTCCACCGTGTACGTGCCCGACGGCTGCCTGAAGTTCGCGCCGCACCCTGAGAAGTTCGAGGGCGACACCCTGGTGAACC"
    "GTATCGAGCTGAAGGGCATCGACTTCAAGGAGGACGGCAACATCTTGGGCCACAAGCTGGAGTACAACTTCAAGTCCGTGAA"
    "GATCCCCGGCAACGGCCCTTGAATGGATTTTCGCTCAGTACTTCTACGGTAAGGAAATGGCTCTGAAGGACGACGGCACGGG"
    "AGTCCCTGTCGATACCGGCAAGCTGAAGGTGCGCGAGGCCGCCCAAGAGGGACTGTTCCTGGGTGATGGCGGCCTGGAATGG"
    "CTTCGTACCATGGGAACGGATCGTGCTGCTGACCCTGACAAGGACCTGATCGCTGAGGGCGAGCTGTCCCTGAAGTACAGC"
    "TTCGCCAGCCACAACTTCTTCAACAAGGACGAGATCAACCATCACGGCAAGGACATGCTGAAGGCTGTCGTGAAGGAACTCC"
    "TGAAGTCCAAGGACGCCGGAATGTTCTCCCTGCTGGAAGACGTGGCCCACTTCTCC"
)
_LAC_PROMOTER = (
    "TTGACCATGATGACCTTTAACGACTTTTTAACGACTTTTAACGACTTTAAACGACTTTTTTTAATTAATGCATTC"
    "GTTGTTGTTTTGGATTCCACACCTGGTGACGACATAGTTGTTGACCCTTTAACAACCTGGCATGGGCTAATAC"
    "CAGCGCTTCTGATTTTTTTCGCGCGGTGATAGTGTTGGTTGATCCTTTAGTTATCGCAATCCTGAACCGGCAGA"
    "TTCGGTGGATGCGGCGCTCGTTGCGGTCTATCGACTGATGTTGAGGAAATAATATATTTTCATGGCCTTACCG"
    "AGACCGCGGTGCTTCTTATTTATATGCTCCACGGGAGGGTGGATCCTACCGATGCCCAGTGCTGCAATCGATA"
    "CGGGTTCTACATACGTCGACATCCCCACCGCCATTGTGTATTACAGGTCACTGCCGACTGACATCGTCCAGGC"
    "GCGCGGTTGTGGTGGTAGGACCTATTTATACCCAGTCTCAGCGTACGTTCCGGCCTGGCACGCTTATCACCCGC"
    "GTGCCAGCAGCGGAAAGCTCGCGCGTCAGCAGCAGTGCCCTGTATGGCCCCCTCTTCCTCCTCAGCCCGGCGG"
    "TTATCTTCGCGACCCTGCCGGGACAGGGCCTCTGCCATCCTTGTCAGTTGCGGCGGCGCAGGTCGCCGTCTTG"
    "GCTTGCTCAATGGCGATGCGCTTGCTGCGTTTATGGCACCGGCCGGAAACGCATTTGGCTATACGCACGCCGC"
    "GCGTGATGCCACGATCGTGGCGGTTTCGTCCTCGGCGCTCTCCGCGCTTTCCAGTCGCCGCCGTTGCGCGTGCG"
    "GCTCGGCGTTTTACGGTAGCGGTTTATCCTCCGCG"
)
_PUC19_MCS = (
    "GAGCTCGGTACCCGGGGATCCTCTAGAGTCGACCTGCAGGCATGCAAGCTTGGCGTAATCATGGTCATAGCTGTT"
    "TCCTGTGTGAAATTGTTATCCGCTCACAATTCCACACAACATACGAGCCGGAAGCATAAAGTGTAAAGCCTGGG"
    "GTGCCTAATGAGTGAGCTAACTCACATTAATTGCGTTGCGCTCACTGCCCGCTTTCCAGTCGGGAAACCTGTCG"
    "TGCCAGCTGCATTAATGAATCGGCCAACGCGCGGGGAGAGGCGGTTTGCGTATTGGGCGCTCTTCCGCTTCCTC"
    "GCTCACTGACTCGCTGCGCTCGGTCGTTCGGCTGCGGCGAGCGGTATCAGCTCACTCAAAGGCGGTAATACGGT"
    "ATCACGCGCCTCGTGGGCCTGAACAGGGAGTTCATAGACACTACGAAAGCCGGCGTACCGGAAAAAGCACCGGA"
    "GCACCGGCATAACGGTGCACGGTGGCTCACAGCGGCGGCCTTAACGGTACGCTGGCCCCACTTGGTCAATCCGG"
    "CGTAGGGTCGACCCGGCGAGGCTGGCCGCAACTCATGGCCCGATCTCGGCTCAACGTCATCAAGGGTGCTCCCG"
    "CCTCCCTATGCGTCCGCCGCCAGCGGTATCAAAACGACCCCGCCAGGCCCTTATCGTCCGCTTCTCGTCCTCAT"
    "CAACCGGGCGATGTCGCTGCTCGTCGCTATCGCAGCCAGGGCAGCCATCGCCATTCCTGCGCCGCCATGCCGGC"
    "GCCGTCATCGTCGGCACCCTGCGCGGCCGGCACCCGCGCGCTTCCGGTTCGCCGATGCGCTCGCTGCGCTCGCT"
    "GCCCTCCCGGACGCGCCGCCGCGCTGCGCCTGGTGG"
)


def _synthetic(seed_text: str, length: int = 400) -> str:
    """Deterministic ATCGN sequence, ~50% GC."""
    rng = random.Random(seed_text)
    parts = []
    while sum(len(s) for s in parts) < length:
        parts.append("GCGTACGTAGCTAGCATCGATCGGATCCGTAGCTAGCTTACGCGATCG"
                     if rng.random() < 0.5 else "ATATGCGCATCGATCGTAGCTAGCATCG")
    return "".join(parts)[:length]


def seed_demo_data():
    """Create demo account, projects and sequences."""
    svc = AccountService()
    ok, result = svc.sign_up("demo", "genestudio-demo-2026", "Demo Researcher")
    if not ok:
        print(f"SEED-FAIL signup: {result}", flush=True)
        return 0, []
    account_id = get_session().account_id

    ps = ProjectService(account_id=account_id)
    ss = SequenceService(account_id=account_id)

    ok1, proj1 = ps.create_project(
        "pUC19 Cloning Study", project_type="sequence_analysis",
        description="Characterization of the pUC19 multiple cloning site and flanking regions.")
    ok2, proj2 = ps.create_project(
        "Reporter Constructs", project_type="sequence_analysis",
        description="GFP variants and promoter elements for expression studies.")
    if not (ok1 and ok2):
        print("SEED-FAIL projects", flush=True)
        return 0, []

    seeds = [
        (proj1.id, "gfp_cds_fragment", _GFP_FRAGMENT, "Plasmid pGLO insert, CDS 5' region"),
        (proj1.id, "lac_promoter_-35_-10", _LAC_PROMOTER, "E. coli lac promoter, -335 to +10"),
        (proj1.id, "puc19_mcs_region", _PUC19_MCS, "pUC19 multiple cloning site, full region"),
        (proj2.id, "gfp_variant_a", _synthetic("gfp_variant_a", 600), "Synthetic GFP variant A"),
        (proj2.id, "promoter_library_01", _synthetic("promoter_library_01", 450), "Synthetic promoter library member"),
        (proj2.id, "terminator_element", _synthetic("terminator_element", 350), "Rho-independent terminator candidate"),
    ]
    seq_ids: list[int] = []
    for project_id, header, seq, notes in seeds:
        ok, s = ss.create_sequence(
            project_id=project_id, header=header, sequence=seq,
            sequence_type="dna", notes=notes,
            tags=["demo", "ngs" if "gfp" in header else "cloning"])
        if ok and getattr(s, "id", None) is not None:
            seq_ids.append(int(s.id))
    print(f"SEED-OK project={int(proj1.id)} sequences={len(seq_ids)}", flush=True)
    return int(proj1.id), seq_ids


def main() -> None:
    project_id, seq_ids = seed_demo_data()

    win = MainWindowPro()
    win_holder.append(win)
    # Fit the whole window on the primary screen - a restored geometry can
    # leave the right edge (and any right-anchored popup) off-screen.
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    ww, wh = min(1200, sw - 40), min(700, sh - 40)
    win.geometry(f"{ww}x{wh}+{(sw - ww) // 2}+{(sh - wh) // 2}")
    win.update_idletasks()
    win.lift()
    win.focus_force()

    def snap(name: str) -> None:
        """Capture the window client area in physical screen pixels."""
        win.update()  # full event + repaint cycle (CTk canvas draws here)
        # ImageGrab reads the screen, not the widget - any overlapping window
        # (terminal, browser, dialog) would be captured instead of the app.
        # Topmost + lift immediately before the grab guarantees app pixels.
        win.attributes("-topmost", True)
        win.lift()
        win.focus_force()
        win.update()
        bbox = _client_rect_px(win)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        img = ImageGrab.grab(bbox=bbox).convert("RGB")
        win.attributes("-topmost", False)
        stem = _next_stem(name)
        img.save(OUT_DIR / f"{stem}.png")
        try:
            top = win.header.winfo_height()
            bottom = h - win.footer.winfo_height()
            if bottom - top > 80:
                img.crop((0, top, w, bottom)).save(OUT_DIR / f"{stem}-content.png")
        except Exception:
            pass
        print(f"SHOT {stem} {diag_data()}", flush=True)

    def visit(i: int) -> None:
        if i >= len(PAGES):
            extra_states()
            return
        page = PAGES[i]
        win._on_navigate(page)
        if page == "workspace" and project_id and seq_ids:
            demo_files = DATA_DIR / "demo_fasta"
            demo_files.mkdir(exist_ok=True)
            (demo_files / "gfp_cds_fragment.fasta").write_text(
                ">gfp_cds_fragment\n" + _GFP_FRAGMENT + "\n")
            (demo_files / "puc19_mcs_region.fasta").write_text(
                ">puc19_mcs_region\n" + _PUC19_MCS + "\n")

            def _load_ws() -> None:
                ws = win.page_manager.pages.get("workspace")
                vm = getattr(ws, "viewmodel", None)
                if vm is not None:
                    try:
                        vm.set_current_project(project_id)
                        vm.load_sequence(seq_ids[0])
                        vm.browse_files(str(demo_files))
                    except Exception as e:
                        print(f"WS-LOAD-FAIL: {e}", flush=True)
            win.after(1200, _load_ws)
        win.after(3000, lambda: (snap(page), win.after(300, lambda: visit(i + 1))))

    def extra_states() -> None:
        win._on_navigate("dashboard")
        win.after(1200, lambda: (
            win.header._show_notifications(),
            win.after(900, lambda: (diag_panel("notifications"), snap("notifications"))),
            win.after(1800, lambda: (
                win.header._show_notifications(),  # close
                win.header._show_profile_menu(),
                win.after(800, lambda: (diag_panel("profile_menu"), snap("profile_menu"))),
                win.after(1800, lambda: (
                    win.header._show_profile_menu(),  # close
                    pattern_results_state(),
                )),
            )),
        ))

    def pattern_results_state() -> None:
        win._on_navigate("pattern_matching")
        win.after(1200, lambda: (
            _drive_pattern_search(win, project_id, seq_ids),
            win.after(8000, lambda: (
                snap("pattern_results"),
                win.after(400, feature_states),
            )),
        ))

    def feature_states() -> None:
        """Dialogs, tabs, generated content - the feature-level captures."""
        _state_settings_tabs()

    def _state_settings_tabs() -> None:
        win._on_navigate("settings")
        win.after(1400, lambda: (
            _find_tabview(win, "Preferences"),
            snap("settings_preferences"),
            win.after(500, lambda: (
                _find_tabview(win, "Advanced"),
                snap("settings_advanced"),
                win.after(500, _state_project_dialogs),
            )),
        ))

    def _state_project_dialogs() -> None:
        win._on_navigate("projects")
        win.after(1400, lambda: (
            _open_create_project_dialog(),
            snap_union("dlg_new_project"),
            win.after(500, lambda: _close_top_dialogs(_state_seq_dialogs)),
        ))

    def _state_seq_dialogs() -> None:
        win._on_navigate("sequence_management")
        win.after(1400, lambda: (
            _open_batch_dialog("tag"),
            snap_union("dlg_batch_tag"),
            win.after(600, lambda: _close_top_dialogs(_seq_export_dialog)),
        ))

    def _seq_export_dialog() -> None:
        _open_batch_dialog("export")
        snap_union("dlg_batch_export")
        win.after(600, lambda: _close_top_dialogs(_seq_metadata_dialog))

    def _seq_metadata_dialog() -> None:
        _open_metadata_dialog()
        snap_union("dlg_metadata_edit")
        win.after(600, lambda: _close_top_dialogs(_state_reports))

    def _state_reports() -> None:
        win._on_navigate("reports")
        win.after(1400, lambda: (
            _generate_report(),
            win.after(2500, lambda: (
                snap("reports_generated"),
                win.after(400, _state_analysis),
            )),
        ))

    def _state_analysis() -> None:
        win._on_navigate("analysis")
        win.after(1400, lambda: (
            _drive_analysis(project_id, seq_ids),
            win.after(6000, lambda: (
                snap("analysis_results"),
                win.after(400, _state_visualization),
            )),
        ))

    def _state_visualization() -> None:
        win._on_navigate("visualization")
        win.after(1400, lambda: (
            _drive_visualization(seq_ids),
            win.after(5000, lambda: (
                snap("viz_line_chart"),
                win.after(400, _state_search),
            )),
        ))

    def _state_search() -> None:
        win._on_navigate("dashboard")
        win.after(1000, lambda: (
            _drive_search("gfp"),
            win.after(1800, lambda: (
                snap("search_results"),
                win.after(400, _state_auth_dialog),
            )),
        ))

    def _state_auth_dialog() -> None:
        _open_signin_dialog()
        snap_union("dlg_sign_in")
        win.after(600, lambda: _close_top_dialogs(_state_light_theme))

    def _state_light_theme() -> None:
        win._on_navigate("settings")
        win.after(1200, lambda: (
            _apply_theme("light"),
            win._on_navigate("dashboard"),
            win.after(1600, lambda: (
                snap("dashboard_light"),
                win.after(400, lambda: (
                    _apply_theme("dark"),
                    win.after(800, finish),
                )),
            )),
        ))

    def finish() -> None:
        print("DONE", flush=True)
        win.after(400, win.destroy)

    win.after(1800, lambda: visit(0))
    win.mainloop()


def _client_rect_px(win) -> tuple[int, int, int, int]:
    """Client-area rectangle in physical screen pixels via Win32.

    Tk's winfo_rootx/y report logical coordinates which can disagree with
    the physical pixel grid under DPI scaling; ImageGrab needs physical.
    """
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    tid = win.winfo_toplevel().winfo_id()
    pt = wintypes.POINT(0, 0)
    user32.ClientToScreen(tid, ctypes.byref(pt))
    rect = wintypes.RECT()
    user32.GetClientRect(tid, ctypes.byref(rect))
    return (pt.x, pt.y, pt.x + rect.right, pt.y + rect.bottom)


def diag_panel(kind: str) -> None:
    """Report whether the open popup actually maps inside the window."""
    try:
        panel = (win_holder[0].header.notification_center._panel
                 if kind == "notifications"
                 else win_holder[0].header.account_menu._menu)
        if panel is None:
            print(f"DIAG {kind}: no panel", flush=True)
            return
        win = win_holder[0]
        inside = (panel.winfo_rootx() >= win.winfo_rootx()
                  and panel.winfo_rooty() >= win.winfo_rooty()
                  and panel.winfo_rootx() + panel.winfo_width() <= win.winfo_rootx() + win.winfo_width()
                  and panel.winfo_rooty() + panel.winfo_height() <= win.winfo_rooty() + win.winfo_height())
        print(f"DIAG {kind}: mapped={panel.winfo_ismapped()} "
              f"geom=({panel.winfo_rootx()},{panel.winfo_rooty()},"
              f"{panel.winfo_width()}x{panel.winfo_height()}) inside={inside}", flush=True)
    except Exception as e:
        print(f"DIAG {kind}: {e}", flush=True)


win_holder: list = []
open_dialogs: list = []
_shot_n = [0]


def _next_stem(name: str) -> str:
    stem = f"{_shot_n[0]:02d}-{name}"
    _shot_n[0] += 1
    return stem


def _page(win, name: str):
    return win.page_manager.pages.get(name)


def _find_tabview(win, tab_name: str) -> None:
    """Locate the settings CTkTabview and switch to the named tab."""
    import customtkinter as ctk

    def walk(w):
        for ch in w.winfo_children():
            if isinstance(ch, ctk.CTkTabview):
                try:
                    ch.set(tab_name)
                    return True
                except Exception:
                    return False
            if walk(ch):
                return True
        return False

    walk(_page(win, "settings") or win)


def _track(dialog) -> None:
    open_dialogs.append(dialog)


def _close_dialogs_then(win, nxt) -> None:
    for d in list(open_dialogs):
        with contextlib.suppress(Exception):
            d.destroy()
    open_dialogs.clear()
    win.after(400, nxt)


def _open_create_project_dialog() -> None:
    from genestudio.ui.pages.projects_page import CreateProjectDialog

    page = _page(win_holder[0], "projects")
    dlg = CreateProjectDialog(page, page.viewmodel)
    _track(dlg)


def _open_batch_dialog(kind: str) -> None:
    from genestudio.ui.pages.sequence_management_page import BatchOperationDialog

    page = _page(win_holder[0], "sequence_management")
    dlg = BatchOperationDialog(page, kind, 3)
    _track(dlg)


def _apply_theme(mode: str) -> None:
    """Stage + save the theme setting so _apply_appearance runs live."""
    try:
        page = _page(win_holder[0], "settings")
        page.viewmodel.set_value("theme", mode)
        page.viewmodel.save()
    except Exception as e:
        print(f"THEME-FAIL {mode}: {e}", flush=True)


def _open_signin_dialog() -> None:
    from genestudio.ui.components.auth_dialog import SignInDialog
    from genestudio.ui.viewmodels.account_viewmodel import AccountViewModel

    dlg = SignInDialog(win_holder[0], AccountViewModel())
    _track(dlg)


def _open_metadata_dialog() -> None:
    from genestudio.ui.pages.sequence_management_page import MetadataEditDialog

    page = _page(win_holder[0], "sequence_management")
    dlg = MetadataEditDialog(page, {
        "header": "gfp_cds_fragment",
        "sequence_type": "dna",
        "notes": "Plasmid pGLO insert, CDS 5' region",
        "tags": ["demo", "ngs"],
    })
    _track(dlg)


def _generate_report() -> None:
    page = _page(win_holder[0], "reports")
    try:
        page.viewmodel.generate("quality")
    except Exception as e:
        print(f"REPORT-FAIL: {e}", flush=True)


def _drive_analysis(project_id: int, seq_ids: list[int]) -> None:
    page = _page(win_holder[0], "analysis")
    vm = getattr(page, "viewmodel", None)
    if vm is None:
        return
    try:
        vm.set_current_project(project_id)
    except Exception as e:
        print(f"ANALYSIS-FAIL project: {e}", flush=True)
        return

    def run() -> None:
        try:
            seqs = vm.get_state("available_sequences", [])[:2]
            if not seqs:
                print("ANALYSIS-FAIL no sequences loaded", flush=True)
                return
            vm.select_analysis_type("gc_content")
            vm.run_analysis("gc_content", seqs, {"window_size": 100})
        except Exception as e:
            print(f"ANALYSIS-FAIL run: {e}", flush=True)

    win_holder[0].after(2500, run)


def _drive_visualization(seq_ids: list[int]) -> None:
    page = _page(win_holder[0], "visualization")
    vm = getattr(page, "viewmodel", None)
    if vm is None or not seq_ids:
        return
    try:
        vm.create_plot("line", [{
            "type": "sequence",
            "source_id": seq_ids[0],
            "data_type": "gc_content",
        }], {"title": "GC Content Across CDS"})
    except Exception as e:
        print(f"VIZ-FAIL: {e}", flush=True)


def _drive_search(text: str) -> None:
    entry = getattr(win_holder[0].header, "search_entry", None)
    if entry is None:
        return
    try:
        entry.delete(0, "end")
        entry.insert(0, text)
        entry.event_generate("<KeyRelease>")
        entry.update()
    except Exception as e:
        print(f"SEARCH-FAIL: {e}", flush=True)


def _close_top_dialogs(nxt) -> None:
    _close_dialogs_then(win_holder[0], nxt)


def diag_data() -> str:
    """Evidence that the current page actually rendered data at capture time.

    Counts Treeview rows and ViewModel list-state lengths so every SHOT line
    proves (or disproves) that seeded data reached the pixels.
    """
    import tkinter.ttk as ttk

    win = win_holder[0]
    page = win.page_manager.pages.get(win.page_manager.current_page)
    if page is None:
        return "data=?"
    rows = 0

    def walk(w):
        nonlocal rows
        if isinstance(w, ttk.Treeview):
            rows += len(w.get_children())
        for c in w.winfo_children():
            walk(c)

    walk(page)
    lists = []
    vm = getattr(page, "viewmodel", None)
    if vm is not None:
        state = getattr(vm, "_state", None) or getattr(vm, "state", {})
        if isinstance(state, dict):
            for k, v in state.items():
                if isinstance(v, (list, dict)) and v:
                    lists.append(f"{k}={len(v)}")
    return f"rows={rows} lists=[{','.join(lists[:6])}]"


def snap_union(name: str) -> None:
    """Capture covering the main window plus any open dialog toplevels."""
    win = win_holder[0]
    win.update()
    win.attributes("-topmost", True)
    for d in list(open_dialogs):
        with contextlib.suppress(Exception):
            d.lift()
    win.lift()
    win.focus_force()
    win.update()
    rects = [_client_rect_px(win)]
    for d in list(open_dialogs):
        with contextlib.suppress(Exception):
            rects.append(_client_rect_px(d))
    x1 = min(r[0] for r in rects)
    y1 = min(r[1] for r in rects)
    x2 = max(r[2] for r in rects)
    y2 = max(r[3] for r in rects)
    img = ImageGrab.grab(bbox=(x1, y1, x2, y2)).convert("RGB")
    win.attributes("-topmost", False)
    stem = _next_stem(name)
    img.save(OUT_DIR / f"{stem}.png")
    print(f"SHOT {stem} {diag_data()}", flush=True)


def _drive_pattern_search(win, project_id: int, seq_ids: list[int]) -> None:
    try:
        page = win.page_manager.pages.get("pattern_matching")
        vm = getattr(page, "viewmodel", None)
        if vm is None or not project_id or not seq_ids:
            return
        vm.set_current_project(project_id)
        vm.set_search_pattern("ATG")
        vm.select_algorithm("boyer_moore_bad_char")

        def _run() -> None:
            # available_sequences loads async via set_current_project; select
            # only once it has arrived or selected_sequences stays empty.
            avail = vm.get_state("available_sequences", [])
            if not avail:
                win.after(1000, _run)
                return
            vm.select_sequences(seq_ids[:3])
            vm.execute_pattern_search()

        win.after(2000, _run)
    except Exception as e:  # screenshot harness must never crash the tour
        print(f"DRIVE-FAIL pattern: {e}", flush=True)


if __name__ == "__main__":
    main()
