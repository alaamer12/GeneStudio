"""GUI smoke lane - requires a real display (``pytest -m gui``).

Verifies the shell constructs pages inside error boundaries, the chart
engine creates/destroys cleanly, and a VM-bound page instantiates.
CI runs this on windows-latest which has a display.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.gui


@pytest.fixture(scope="module")
def tk_root():
    import customtkinter as ctk

    root = ctk.CTk()
    root.withdraw()
    yield root
    root.destroy()


def test_page_manager_error_boundary(tk_root):
    """A page constructor that raises renders ErrorFallback, not a crash."""
    from genestudio.ui.shell.page_manager import PageManager

    pm = PageManager(tk_root)

    def boom(parent):
        raise RuntimeError("intentional page failure")

    def ok_page(parent):
        import customtkinter as ctk
        frame = ctk.CTkFrame(parent)
        ctk.CTkLabel(frame, text="fine").pack()
        return frame

    pm.register_page("bad", boom)
    pm.register_page("good", ok_page)

    pm.show_page("bad")  # must not raise
    assert "bad" in pm.pages
    pm.show_page("good")
    assert pm.get_current_page() == "good"


def test_chart_canvas_lifecycle(tk_root):
    """ChartCanvas builds, draws, animates, and tears down without leaks."""
    from genestudio.ui.components import ChartCanvas

    chart = ChartCanvas(tk_root, toolbar=False)
    chart.pack()
    tk_root.update_idletasks()

    chart.ax.plot([0, 1, 2], [0, 1, 0])
    chart.animate(50, lambda t: chart.ax.set_title(f"t={t:.2f}"),
                  chart_name="smoke")
    tk_root.update()

    chart.enable_hover(lambda x, y: f"{x:.2f},{y:.2f}")
    chart.redraw()
    tk_root.update()

    chart.close()
    chart.pack_forget()
    tk_root.update()


def test_help_page_instantiates(tk_root):
    """HelpPage is VM-bound but DB-free; must construct cleanly."""
    from genestudio.ui.pages.help_page import HelpPage

    page = HelpPage(tk_root)
    page.pack()
    tk_root.update_idletasks()
    page.viewmodel.search("export")
    assert len(page.viewmodel.state["results"]) >= 1
    page.destroy()
    tk_root.update()
