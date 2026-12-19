# Using GeneStudio Pro

This guide walks through the application's twelve workspace pages, the core
analysis workflows, and where your data lives. For installation see
[INSTALL.md](INSTALL.md); for what the project is and why it exists see
[README.md](README.md).

## First launch

1. Start the app (`uv run genestudio`).
2. Create a local account via the sign-up dialog — username, password, and
   displayed recovery codes (store them; they are the only password-reset
   path).
3. You land on the **Dashboard**: project stats, recent activity, and quick
   actions.

All data is local. Accounts provide per-user isolation inside the shared
DuckDB database; there is no network account system.

## The workspace

The shell is a sidebar navigator plus a persistent header (global search,
notifications, account menu) and a status footer.

| Page | What it does |
|---|---|
| Dashboard | Overview cards, recent projects/sequences, quick actions |
| Projects | Create, edit, archive, and delete projects; each project groups sequences and analyses |
| Workspace | Sequence editor — scrollable viewer, in-editor find, undo/redo, per-sequence operations |
| Sequence Management | Tabular list of sequences with search, filter, sort, pagination, batch tag/delete/export, metadata editing, and file import |
| Analysis | Pick an analysis type (GC content, pattern search, translation, reverse complement, suffix array, approximate match, overlap graph), choose sequences, set parameters, run |
| Pattern Matching | Dedicated pattern-search workbench with algorithm selection, threshold controls, highlighted match positions, and result export |
| Visualization | Build 2D/3D plots (line, bar, scatter, pie, donut, heatmap) from sequence, analysis, or project data with zoom/pan and PNG/SVG/PDF export |
| Graph Analysis | Overlap-graph construction and exploration over sequence sets |
| Reports | Generate HTML/PDF/Markdown reports from templates (analysis summary, quality, custom) over live data; open or delete past reports |
| Export | Batch export sequences or analysis results to FASTA, GenBank, CSV, JSON, or XLSX with an export history |
| Settings | Appearance (dark/light theme, color scheme, font size), preferences, and advanced options — all persisted per account |
| Help | Contextual documentation for algorithms and features |

## Core workflows

### Import sequences

**Sequence Management → Import** accepts FASTA (`*.fasta *.fa *.fas *.fna
*.ffn *.faa *.frn`), GenBank, and CSV files. Sequences land in the selected
project with their parsed headers, notes, and tags.

### Run an analysis

**Analysis** → choose a type from the sidebar → the page shows its parameters
→ select one or more sequences → **Run Analysis**. Results render in the
results pane and raise a success notification. Supported types: GC content,
pattern matching, translation, reverse complement, suffix array, approximate
match (Hamming/edit distance), and overlap graph.

### Search for patterns

**Pattern Matching** → enter a DNA pattern → choose the algorithm and
thresholds → select target sequences → run. Matches are highlighted with
positions; results can be exported.

### Visualize

**Visualization** → pick a plot type → choose a data source (sequence GC
content, analysis results, project summary, or custom) → **Create Plot**.
Charts support hover inspection, zoom/pan, legend toggling, and image export.

### Generate a report

**Reports** → pick a template → **Generate**. Reports render from live
repository data in HTML, PDF, or Markdown and appear in the reports table.

### Export data

**Export** → choose kind (sequences or results), source project, format, and
options (metadata, results inclusion, compression) → set an output directory
→ run. Every export is logged in the history pane with a completion
notification.

## Shell features

- **Global search** (header): searches sequences, projects, and analyses
  across your account; results deep-link into the owning page.
- **Notification center** (header bell): in-app notifications for completed
  exports, finished analyses, and system events.
- **Account menu** (header avatar): profile, theme shortcut, sign out,
  lock, and account management.
- **Status footer**: connection/state indicators and progress for background
  work.

## Settings

**Settings → Appearance**: Dark / Light / System theme, color scheme (blue,
green, purple, red), and font-size slider — changes apply live and persist
per account. **Preferences** and **Advanced** tabs hold the remaining
persisted options.

## Data and privacy

- Database: DuckDB file under the platform user-data directory
  (`GeneStudio/<username>/genestudio.db` inside the OS user-data dir — see
  INSTALL.md for exact paths per platform).
- Logs and window state live alongside it; nothing leaves the machine except
  an optional update check.
- Sign out locks the session; closing the window saves geometry and state.

## Keyboard and mouse notes

- Sequence viewer supports click-drag selection, in-viewer search, and
  undo/redo (`Ctrl+Z` / `Ctrl+Y`).
- Charts: scroll to zoom, middle-drag to pan, hover for crosshair values.
- Tables: click rows to select; double-click a sequence row to edit metadata.
