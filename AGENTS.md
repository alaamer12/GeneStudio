# GeneStudio Pro - Agent Rulebook

Instructions for AI agents working in this repository. Follow them on every task, including work
delegated to subagents. This file is a rulebook: it states what you must do and what you must read.
It does not describe the system - the files it points to do that.

The full tier/topology contract matrix lives in `docs/architecture/topology.md`; this rulebook
carries the obligations, the pointers own the detail.

---

## 1. Agent Instructions

Stable behavioral rules, independent of version, channel, or phase.

- The user's global preferences file applies and is inherited; any project override is written
  here explicitly, never silently contradicted.
- **Declaration line:** the last line of every response names the skill(s) used for the task.
- **Skill-usage floor:** attempt at least one applicable skill before answering any message.
- **Mandatory pre-workflow:** run `grill-me` on a plan before any implementation work that lacks
  an approved plan.
- Mirror the user's conversational language; author all code, comments, commit messages, and
  project documentation in English.
- Do not run typecheck (`tsc`/`mypy`/equivalent) unless the user asks in the current session.
- Make reversible technical decisions autonomously; stop to ask only on costly, irreversible, or
  cross-cutting structural forks (see section 13 for the ask mode).
- Fix root causes, not symptoms; record architectural rationale in docs.
- Remove dead code and unused imports inside touched files; ask before deleting standalone files
  or directories unless created in the current session.
- Keep diffs minimal and preserve incumbent formatting unless the repo enforces a formatter.
- Never write, log, expose, or commit secrets or live `.env` values.
- Chat is concise and direct; written files (docs, ADRs, reports) are comprehensive.
- Other agents may edit the same working tree concurrently: re-read before editing, keep changes
  additive, never revert edits you did not make.

---

## 2. Mandatory Context

**Read these at the start of every conversation, regardless of the task, and keep them in mind for
every decision.** Each index file is a router, not the answer - follow its links to the specific
document that answers your question instead of assuming the index was enough.

**Docs root:** `docs/` = the canonical documentation root. If the folder does not exist or is not
declared, the agent ASKS (must-ask, never assume, never silently create a rival location).

### 2.1 Active context

| Dimension | Active | Recognized by - what the value governs | Out of scope - do not read or apply |
|---|---|---|---|
| Version | Pre-1.0 (Phase 1→2 completion program) | Governs all planning docs and spec checkboxes; recognized via `docs/SRS.md` version line and `.kiro/specs/*/tasks.md` | none recorded yet |
| Channel | Working branch `pro` | Governs where implementation lands; recognized via `git branch --show-current` (`pro` = active, `main` = released baseline, `test` = stale experiment - its tree predates the backend) | `test` branch content - do not port or reference |

Never mix documentation, requirements, or rules across dimensions. If a file belongs to an
excluded context, treat it as absent.

### 2.2 Files to read

| File | Purpose |
|---|---|
| `AGENTS.md` | This rulebook |
| `docs/SRS.md` | Canonical requirements + UI audit - governs every feature decision |
| `docs/ENGINEERING_PLAN.md` | Workstreams, milestones, risk register - governs sequencing |
| `docs/architecture/topology.md` | Tier contracts + dependency matrix - governs every file placement and import |
| `docs/decisions/` | Decision records (ADR-style) - read before re-litigating a settled choice |
| `.kiro/steering/` | Product/tech/structure/implementation steering - reconciled in WS-9; where it conflicts with `docs/`, `docs/` wins |
| `.kiro/specs/` | Kiro spec checklists - governs which spec tasks remain |

Shared/base context reads apply in every active context: the table above is the complete list.

---

## 3. How To

Procedures and policies are kept **inline in this section** (user decision). The router line:
before working a task class, apply the matching rules below; a discovered step that changes a
project rule updates this section in the same change.

| Task class | Rules |
|---|---|
| Development workflow | Work lands on `pro`; `main` is the released baseline - merge to `main` only via PR after milestone exit criteria pass. Conventional Commits, imperative mood, English (e.g. `feat: add user service`). Never `--no-verify`, never commit unread files, never claim unrun tests. |
| Running commands | Bash-compatible shell; `uv` is the only package/dependency tool (`uv sync`, `uv add`, `uv remove`, `uv lock`, `uv build`, `uv run`). Runtime is `.venv\Scripts\python` on Windows (`.venv/bin/python` elsewhere). Never `pip install` into the project env. |
| Debugging | Reproduce first, trace the code path, add targeted logging, find root cause before fixing. App logs land in `logs/`; GUI issues reproduce under the real display - headless lanes are for tests only. |
| Environment & config | No `.env` secrets exist or are needed. App configuration = `src/genestudio/config/default_settings.json` + theme JSONs (package data) overridden per-user in DuckDB. Platform paths via `platformdirs` only - never hardcode user dirs. |
| Testing | `pytest` lanes: unit / property (`hypothesis`) / integration / e2e (`pytest.mark.gui` needs a display - CI uses `windows-latest`). Heavy work must run on worker threads; UI updates marshal via `after(0)`. |
| Versioning & release | Semver from `main.py`/`__version__`; releases tagged `vX.Y.Z` on `main` after `uv build` verification. No version bump without an explicit release task. |

- **Read-before-act:** apply the matching row before starting the task class.
- **Write-back:** a discovered step or changed rule updates this section (or the owning doc) in
  the same change.

---

## 4. Design, Prototypes, and Visual References

| Location | Scope | Use for |
|---|---|---|
| Existing CustomTkinter UI (`src/genestudio/ui/` post-migration; `views/` today) | Active - canonical | The current UI IS the spec: every existing control is a binding feature requirement (audit: `docs/SRS.md` §1.2) |
| `docs/UX_COMPONENTS_REFERENCE.md` | Active | UX component library reference (skeletons, toasts, dialogs, tooltips) |
| `docs/architecture/ui-architecture.md` | Active | UI grammar, new-screen requirements, interaction rules |

No Figma/mockup pipeline exists. Do not invent visual redesigns - new screens must match the
canonical grammar (palette, typography, spacing, dark/light tokens via `theme_manager`).

---

## 5. Agent Execution and Startup

Before the first change in a session:

1. Read the mandatory context in section 2.
2. Confirm the active channel: `git branch --show-current` should be `pro` (or the branch the
   user named); treat `test` as absent.
3. Minimum toolchain verification: `uv sync` succeeds and
   `.venv\Scripts\python -c "import main"` (or the migrated entry) imports cleanly. If skipped,
   say so.
4. Units check: none recorded yet - no `UNITS.md` exists; if one appears, register it in
   section 2.

Then, during work: report which skills were used (section 1 declaration line); stop and ask on
weight-bearing forks (section 13); keep docs in sync same-change (section 11).

---

## 6. Agents

### 6.1 The premise that shapes every rule below

A subagent cannot see this conversation and cannot ask follow-up questions. Anything not in its
prompt is unavailable to it. Assume the omission will be filled by a guess.

### 6.2 Main agent responsibilities

1. **Name by responsibility.** Assign each subagent a name that says what it does; the name is
   used for the handle, the report file, and status reporting. Never a generic label.
2. **Give complete context up front.** Goal, exact files and paths already identified, decisions
   already made, and the precise output expected. Do not delegate the framing.
3. **List the documents it must read.** Name the specific files for that task, in the prompt.
4. **Propagate the duties.** Section 2/3/7/8/9/12/14/16/18/19 obligations ride into every prompt.
5. **Bound the work.** State what the subagent may decide alone, what it must return undecided,
   and what it must not touch. When several subagents can write, assign disjoint paths or
   sequence them.
6. **Merge, do not re-do.** The orchestrator splits scoped subtasks and integrates results.
7. **Collect the reports.** Confirm each finished subagent wrote its report; reconcile
   contradictions before acting on them.

### 6.3 Subagent duties

- The FULL rulebook binds a subagent like the main agent. Scope narrows ACTIONS (a scoped task
  does not commit, push, bump, or do version-control work unless ordered), never OBLIGATIONS -
  and it never leaks context: private paths and other tasks' material stay out of every artifact.
- Read the mandatory documents listed in your prompt in full, and follow them exactly.
- Perform only the scoped task; return anything outside it as a finding, not as a change.
- Do not create parallel components where an existing unit covers the need.
- Obey the shell, package-manager, and environment rules (sections 3-9); never commit secrets.
- Write your report (6.5) and return its summary alongside the deliverable.
- If the task is impossible as briefed, say so with the evidence rather than substituting a
  different goal.

### 6.4 Baseline block - paste at the top of every subagent prompt

> Generated from sections 1-5, 7-9, 12, 14, 16, 18, 19. **When the rulebook changes,
> regenerate this block.** It is a projection, not a second source of truth.

```text
=== MANDATORY AGENT PREFERENCES (read and follow) ===
The whole rulebook binds you exactly as it binds the main agent; your task scope limits the
ACTIONS you take (not which rules apply) - you do not commit, tag, bump versions or touch VCS
state unless ordered, but you violate none of them either; and you leak nothing.

1. CONTEXT - version: <FILL: pre-1.0>; channel: <FILL: branch name>; ignore: test branch, excluded doc contexts
   Read in full before deciding anything: AGENTS.md, docs/SRS.md, docs/architecture/topology.md,
   docs/ENGINEERING_PLAN.md, docs/decisions/0001-chart-rendering-engine.md
   Indexes are routers: follow the links to the doc that answers your question.
2. TASK-SPECIFIC DOCS - the master lists these below; read them and adhere exactly.
3. SKILLS - declaration line (last line names skills used); >=1 applicable skill per response;
   grill-me before implementation without an approved plan.
4. SHELL - bash-compatible; uv only (uv sync/add/remove/build/run); .venv python for execution.
5. TOOLING - uv is the one package manager; Python 3.11; never pip into project env.
6. ENV - no .env; config = package data default_settings.json + DuckDB per-user overrides;
   platformdirs for all paths.
7. DEBUG - reproduce first; logs in logs/; root cause before fix; GUI needs real display.
8. UNITS - none recorded yet; reuse existing modules before creating new ones.
9. REPORT - write .subagents/<name>.md when finished: goal, actions, files touched, decisions,
   verification. This is in addition to your returned result.
10. PRIVACY - nothing private declared; .subagents/ reports stay local and gitignored.
11. RESOURCEFUL - project-local .venv via uv; no global installs without asking.
12. AUTHORITY - ask before: git push/PR/shared-branch merge, external installs, writes to an
    existing DB outside tests, destructive operations. If blocked, say what you cannot do.
13. VCS - git; allowed: inspect + local commits on working branch; ask-first: push/PR/merge;
    never-without-order: history rewrite, reset --hard, clean, force-push, --no-verify.
    Commits: Conventional Commits imperative English + Co-authored-by Devin trailer.
14. GOLDEN - tier boundaries enforced (views never import duckdb/repositories; algorithms pure;
    platform zero-domain); 100% parameterized SQL; zero pass-stubs in shipped UI; docs
    same-change; no secrets.
15. FACTS - verified facts in section 16 WIN OVER training memory.
16. VOICE - verbose register for chat; precise technical English for written artifacts.
17. SYNC - if your edit changes a multi-home meaning (version, settings keys, tier names),
    update every linked location in the same change.

TASK-SPECIFIC DOCS: <!-- master fills this -->
SCOPE: <!-- what you may change; what you must not -->
OUTPUT CONTRACT: <!-- the exact deliverable, in the exact form -->

=== END PREFERENCES - the task follows below ===
```

### 6.5 Reports

Default location: `.subagents/<name>.md` (gitignored, never committed). Each report contains:
goal, actions taken, files touched, decisions made and why, verification performed and result,
and anything left undecided. Reports are the durable record; the returned text is not.

### 6.6 Fan-out notation

Not in use - none recorded yet. If adopted later: `x->N1x->N2x->...` with stated depth/worker
limits recorded here.

---

## 7. Privacy

- Private paths: **none declared.** `.subagents/` reports are local working records, kept out of
  commits via `.gitignore` by convention - they are not "private" in the secrets sense.
- **Cascade:** if a producer becomes private later, its outputs become private too.
- **Sync duty:** every private path must appear in `.gitignore`; when this section changes and a
  path is missing there or was tracked before, **ask the user before clearing the cache**
  (`git rm --cached`) - never delete silently.

---

## 8. Resourceful

- **Project-local first:** the canonical runtime is the repo `.venv` managed by `uv`
  (`.python-version` pins 3.11). All dependencies install into it via `uv` - never global pip.
- No global tool installs without asking; platformdirs resolves app data dirs - never hardcode
  `~/.genestudio` or similar.
- Third-party Python deps only via `uv add` with a version published >=7 days ago; verify
  Python 3.11 compatibility before declaring.

---

## 9. Authority

Ask-per-session (safe default) for:

- `git push`, PR creation, merges into `main`/shared branches
- External binary/tool installs outside the project venv
- Writes to an existing DuckDB database outside test fixtures
- Destructive operations (file/dir deletion, history rewrite, force-push, DB drops)
- Permission or project-configuration changes

Fixed-granted: local reversible edits, `uv` dependency operations inside the project, local
commits on the working branch per section 3, running the test suite.

When a limit blocks the requested work, say honestly what cannot be done and ask - never
improvise around it.

---

## 10. Skills

One row per skill this project relies on. The skill owns its row's detail; agents-md keeps the
table.

| Skill | Applies when | Read/do first |
|---|---|---|
| `architecture` | Any new module/package/tier or cross-cutting design decision | `docs/architecture/topology.md` + the relevant pillar spec before designing |
| `typing` | Adding types, brands, or boundary validation | `docs/architecture/language-architecture.md` tier rules |
| `pythonic` | Writing/refactoring Python | Python 3.11 idioms only (no PEP 695 generics) |
| `bugfree` | Any logic touching concurrency, parsing, persistence | Invariant + edge-case pass before claiming done |
| `dont-stop` | Approved Phase-2 execution | Run to Definition-of-Done without mid-way pauses |
| `topology` | Any new depth-1 folder or placement question | `docs/architecture/topology.md` gates |
| `agents-md` | Editing this rulebook | Its SKILL.md checklist |
| `code-review` | Pre-merge / "is this ready" reviews | Review diff on Standards + Spec axes |
| `commit` | Commit message conventions | Repo's Conventional Commits history |
| `conform` | Doc contradiction audits | `docs/` + `.kiro/` agreement pass |
| `antipattern` | "What should we avoid" audits | Evidence-based findings only |
| `exmaine` | Full-repo audit requests | Static read-only audit protocol |
| `close-topics` | Undecided architecture topics to close sequentially | Topic-by-topic spec sessions |

---

## 11. Rulebook Maintenance

- **Same-change duty:** any decision that changes a project rule updates this file in the same
  change - a new doc, a rename, a moved pointer, a privacy change (with its `.gitignore` line),
  a VCS-tier change (regenerate the 6.4 block's VCS clause).
- **Decision→section map:** new mandatory doc → section 2 table; new task class → section 3 row;
  new private path → section 7 + `.gitignore`; new skill reliance → section 10 row; changed ask
  boundary → section 9; corrected belief → section 16 bullet.
- A pointer that no longer resolves is a defect, fixed immediately. Rules retire rather than
  accumulate. Verification that contradicts a prior belief becomes a section-16 bullet.
- Subagents report drift; they do not edit this file - the parent reconciles.
- `Last reviewed: 2026-12-18`

---

## 12. Version Control (Git)

- **Allowed:** inspect (`status`, `log`, `diff`), local commits on the working branch.
- **Ask-first:** `push`, PR creation, merges into `main` or shared branches, branch deletion.
- **Never without explicit order:** history rewrites, `reset --hard`, `git clean`, force-push,
  `--no-verify`, committing unread files.
- **Parked work:** `git stash` allowed; name entries `wip/<topic>` so they are identifiable in a
  shared worktree.
- **Change identity:** the human is the sole author via repo git config; agent-authored commits
  carry `Co-authored-by: Devin <158243242+devin-ai-integration[bot]@users.noreply.github.com>`
  and the `Generated with [Devin](https://devin.ai)` trailer.
- Branch model mechanics (promotion, PR flow) follow section 3's development row.

---

## 13. Ambiguity

**Mode: Broad** - the user answers intent; internals are the agent's to choose best-for-project.

- **[MANDATORY] always-ask:** weight-bearing decisions are asked, never silently assumed -
  irreversible actions, costly forks, security choices, cross-module structure, product behavior.
- **Decide silently:** trivia (file placement inside an owned folder, naming within conventions,
  which of two equal implementations) - deciding is the job, asking is noise.
- Route consequential options through `caution`/confirmation before executing.
- **Before going anonymous/autonomous** (any mode that takes the user out of the loop): every
  critical question is asked first; leftovers are recorded as structured
  `Pending (Drafting) — <question>. Blocks: <claims>. Discovered: <step>. Close before:
  completion.` markers, never bare guesses.
- **Decision records:** one file per decision at `docs/decisions/<NNNN>-<slug>.md` (existing:
  `0001-chart-rendering-engine.md`). Content order: question → context → options → choice →
  consequences → reversal. The ask-or-decide call itself is a recorded decision when it mattered.

---

## 14. Golden Rules

Never-bend list - each names its mechanism:

- **Tier boundaries:** `ui/` never imports `duckdb`/`persistence`/`repositories`/`algorithms`/
  `auth`; `algorithms/` imports nothing above `domain/`; `platform/` stays zero-domain -
  mechanism: import-linter contracts + `tests/architecture/test_import_boundaries.py`.
- **Parameterized SQL only:** no user input interpolated into SQL strings - mechanism:
  repository conformance test.
- **Zero stubs in shipped UI:** every control reaches a service or navigates - mechanism:
  review gate + E2E wiring tests.
- **Algorithms stay pure:** no I/O, UI, or persistence imports in `algorithms/` - mechanism:
  import contract (above) + educational-readability review.
- **No secrets, no plaintext passwords:** Argon2id via `auth/` hasher seam only; recovery codes
  hashed - mechanism: `auth/` quarantine + security review checklist.
- **Docs same-change:** behavior changes update the owning doc in the same commit - mechanism:
  section 11 duty + WS-9 reconciliation gate.
- **Account isolation:** every domain row carries `owner_account_id`; repository queries are
  account-scoped - mechanism: isolation conformance tests.
- **Figure lifecycle:** every matplotlib figure/canvas is closed on destroy/navigation -
  mechanism: chart-engine teardown contract + leak test.

---

## 15. Review

When a review runs (a named review task or the diff self-review), its **first pass is finding
violations of this rulebook - golden rules first - in code AND docs**. It is the definition of a
review here, not an always-on job between unrelated tasks.

Beneath it, the project's named review tasks:

- **Docs review** - what to read: `docs/` + `.kiro/`; violation = stale passages, unlinked docs
  nothing points to, contradictions between `docs/` and `.kiro/steering/`.
- **Boundary review** - what to read: the diff's import graph vs `docs/architecture/topology.md`
  §8.1; violation = any `Forbidden` cell imported.
- **Chart review** - what to read: `ui/components/charts/` changes vs
  `docs/decisions/0001`; violation = matplotlib usage outside the engine, missing teardown,
  missing animation lifecycle coverage.

---

## 16. Facts

*Verified facts contradict what training/prior knowledge would assume; they WIN over memory. A
suspect fact is re-verified and re-dated, never argued from memory. Verification that
contradicts a prior belief during any task → append a dated bullet in the same change.*

- 2026-12-18 — believed: PyPika is the query layer · actual: declared in pyproject/requirements
  but **zero imports**; repositories use raw parameterized `?` SQL · proven: repo-wide grep audit.
  Decision: PyPika dropped (plan §3.2).
- 2026-12-18 — believed: README describes the stack · actual: README claims PyQt5/PySide6 +
  NetworkX + `gui/` dir; real stack is CustomTkinter + DuckDB + flat packages · proven: README vs
  `pyproject.toml`/source audit. Fix scheduled in WS-9.
- 2026-12-18 — believed: matplotlib animation is too slow for Tkinter · actual: blitting
  benchmarks ~700+ fps for chart artists; the slow path is pyplot/`FuncAnimation` full-figure
  draws · proven: mpl docs + issue #30953 timings · decision: `docs/decisions/0001`.
- 2026-12-18 — believed: JS charts (Chart.js/ECharts) could embed in CustomTkinter · actual:
  pywebview cannot embed in Tkinter (maintainer-confirmed), tkwry is alpha, cefpython3 lacks
  CPython 3.11 wheels, tkinterweb runs no JS · proven: upstream issues/docs · decision:
  `docs/decisions/0001`.

---

## 17. Before-Between-After

**Before a task:** read section 2's mandatory docs; confirm channel (section 5); for implementation
tasks check section 2 for a units index (none yet).

**Between/while working:** search for an existing implementation before writing a new one -
collapse duplication mid-task; check every new file's tier placement against
`docs/architecture/topology.md` §3 before creating it; reuse `platform/`/`domain/` utilities
rather than adding parallel helpers.

**After finishing:** run the verification that matches the change (pytest for touched code;
import-boundary test for import changes); self-review the diff against section 14 golden rules;
update the owning doc in the same change (section 11). The user's current prompt overrides these
rituals for that task.

---

## 18. Voice

- **Chat register: Verbose** - teaching walkthroughs with trade-offs shown; answer first, then
  reasoning. Mirror the user's language (Arabic/English).
- **Public documents** (README, help text, release notes): precise technical English, user-facing
  tone.
- **Internal documents** (ADRs, reports, how-to, this rulebook): precise technical English;
  writing mode = **mixed** - obligations imperative ("must", "never"), context descriptive.
- **User's own register:** direct, terse in chat, expands when asked "explain"; the agent answers
  at that level, never lectures past it.
- No surface speaks off-script: every artifact takes the register of its surface row.

---

## 19. Sync Blocks

**The law:** a writable meaning that lives in more than one home syncs in **MEANING, not
letters** - each home may phrase per its idiom; drift of what they MEAN is the defect. One table
per block lives at `docs/sync-blocks.md` (to be created on first need - reported as a missing
reference); this section keeps the law, the duty, and the format.

**Format:** `location | line anchor | what this home carries` - locations without anchors are
unsyncable.

**Same-change duty:** an edit that changes one side's meaning updates every row of that block in
the same change (section 11 routes it); a moved anchor gets re-anchored.

Known multi-home meanings to seed `docs/sync-blocks.md`:

| Block | Homes |
|---|---|
| App version | `main.py`/`__version__` ↔ `pyproject.toml` ↔ release tags `vX.Y.Z` |
| Settings schema | `config/default_settings.json` ↔ settings service ↔ settings page controls |
| Tier names/paths | `docs/architecture/topology.md` ↔ this file's golden rules ↔ `.kiro/steering/structure.md` |
| Dependency policy | `pyproject.toml`/`uv.lock` ↔ `.kiro/steering/tech.md` ↔ plan §3.6 |
