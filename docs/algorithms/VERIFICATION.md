# Algorithm Correctness Verification — GeneStudio Pro

Audit of the `src/genestudio/algorithms/` tier (and the `services/algorithm_service.py`
façade) using the `design-algorithm` method: frame the contract, state falsifiable
hypotheses, cross-check every algorithm against an **independent naive reference**
(a different code path, not a re-implementation of the same logic), diagnose every
break, fix root causes, and keep the checks as permanent learning tests.

**Test suites:** `tests/test_algorithm_correctness.py` (algorithm reference
properties), `tests/test_sequence_formats.py` (format contracts + header
normalization property), `tests/test_chart_engine.py` (scheduler/easing
properties), `tests/test_properties_extended.py` (platform/service
properties incl. LRU model check), `tests/test_platform_components.py`
(debounce/lazy-loader guards). Hypothesis-driven, `deadline=None` because
per-example cost is VM/service setup, not the algorithm itself.

---

## 0. WS-9 re-audit (second pass, post-release-prep)

Scope expanded beyond `algorithms/` to the bespoke mechanisms added during
WS-0..WS-9 (pagination, debounce, caches, animation easings, format
parsers). Method identical: falsifiable claims vs independent references.

### Bugs found and fixed (WS-9)

| # | Location | Defect | Severity | Fix |
|---|---|---|---|---|
| 7 | `algorithms/sequence_formats.py::parse_csv` | Column detection lowercases/strips `fieldnames`, but `csv.DictReader` rows keep raw casing — `row.get("sequence")` missed `"Sequence"`/`" SEQUENCE "` headers, silently dropped **every** record and raised `ValueError`. Any CSV exported by third-party tools with non-lowercase headers was unimportable. | **High** — total import failure on common input | Normalize each row's keys (`strip().lower()`) before lookup |
| 8 | `platform/cache_manager.py::MemoryCache` | LRU eviction ordered by `last_accessed` wall-clock `datetime`. On Windows `datetime.now()` resolution (~15.6 ms) ties are routine; `min()` then evicts an arbitrary (insertion-first) entry — reads stopped mattering, eviction degenerated to FIFO under bursts. | **Medium** — cache thrashing under load | Added monotonic `recency` counter bumped on every put/get-hit; eviction orders by it (verified vs `OrderedDict` LRU model, 25 examples) |
| 9 | `platform/pagination.py::DebounceManager` | Fired `threading.Timer`s left their key in `_timers` forever — unbounded growth on distinct keys (guardrail: every growing quantity needs a bound or an exit). | Low-Medium — slow leak | Timer wrapper removes its own entry after firing, guarded by identity check so a newer same-key timer is never removed |
| 10 | `platform/pagination.py::LazyLoader` | `cache_size=0` made `_add_to_cache` pop from an empty order list → `IndexError` on first page load. | Low — crash on degenerate config | `cache_size = max(1, cache_size)` at construction |
| 11 | `chart_engine/animation.py::EASE_IN_OUT` | Piecewise formula had a derivative discontinuity at `t=0.5` (left 1.5, right 3.0) — a visible speed kink mid-animation. | Cosmetic | Replaced with standard smoothstep `3t²−2t³` (C1-continuous); property test now asserts bounds + monotonicity + endpoints for all shipped easings |
| 12 | `chart_engine/animation.py` | `_pending_handles` dict allocated but never populated — dead field. | Dead code | Removed |

### Verified correct in WS-9 (no changes needed)

| Component | Evidence |
|---|---|
| `parse_genbank` / `to_genbank` | Roundtrip property over generated records (whitespace-normalized headers); LOCUS/DEFINITION/ORGANISM/ACCESSION extraction; ORIGIN block concatenation; `//` record splitting |
| `parse_csv` column semantics | Sequence-column synonyms (`sequence|seq|bases|dna`), header-column synonyms, `key=value` metadata folding, blank-sequence skipping — plus the new normalization property |
| `find_approximate_matches` (edit branch, post-fix re-audit) | Window bound `w ∈ [m−d, m+d]` proven necessary-and-sufficient (`|w−m| ≤ d` is implied by edit distance ≤ d); per-start existence check is complete |
| `edit_distance` / `hamming_distance` | Already reference-tested (WS audit #4); re-confirmed contracts (`ValueError` on unequal lengths) |
| `VirtualScrollManager.get_visible_range` | Invariant property over (total, visible, scroll) incl. overscroll; end-clamp fix from WS-8 holds |
| `ChunkedProcessor` | Coverage property: chunks partition `[0,n)` exactly, no gaps/overlaps |
| `MemoryCache` capacity | `len(_cache) ≤ max_size` asserted every step of the LRU model test |
| `DiskCache` | TTL expiry, metadata roundtrip, LRU cleanup ordering — reviewed; **caveat:** `_is_expired` raises on corrupt `created_at` metadata outside a try block (only reachable with hand-edited `cache_metadata.json`) |
| `AnimationScheduler` | Frame-step tests: eased progress sweeps 0→1, `on_done` once, cancel containment, raising-callback isolation |
| `DebounceManager` | Last-call-wins + fired-timer cleanup unit tests |
| `search_engine` fuzzy path | Dedup by `(type, id)` keeps best score; `SequenceMatcher` ratio weighting; degenerate variations filtered (WS-0 fix) |

### Semantic caveats added (WS-9)

- **`parse_genbank._first_field` takes only the first line of a field.** GenBank
  `DEFINITION`/`ORGANISM` legally wrap across indented continuation lines; the
  parser keeps line 1 only. Headers are best-effort metadata, sequences are
  exact — acceptable, documented.
- **`parse_genbank` splits records on `\n//`** — requires the `//` terminator
  at line start (standard) and tolerates CRLF; a `//` followed by trailing
  text on the same line would mis-split (non-standard input).
- **`parse_csv` normalizes duplicate headers lossily** — two columns that
  differ only by case/space collapse to one key (last wins). Standard CSVs
  don't do this; noted for completeness.
- **`MemoryCache` evicts by logical recency, not access count** — `access_count`
  is tracked but unused in eviction policy (pure LRU). Intentional.
- **`LazyLoader._total_count` is cached forever** until `invalidate_cache()` —
  callers mutating the underlying dataset must invalidate explicitly.

---

## 1. Frame

| Item | Value | Tag |
|---|---|---|
| Purpose | Educational bioinformatics algorithms must return textbook-correct results for all inputs | given |
| Success metric | 100% agreement with naive reference implementations over generated input space | given |
| Invariants | No crashes on edge cases (empty pattern/text, pattern > text, unicode); deterministic; match lists complete and ordered | given |
| Harmed by failure | Wrong teaching output, silent data corruption in sequence management | given |
| Alphabet assumption | Algorithms are generic string matchers; DNA alphabet is a caller concern | assumed |

## 2. Hypotheses tested

Each algorithm got a falsifiable claim: *"output equals the naive reference for
all generated inputs."* Failure hypotheses drawn from the failure-modes catalogue:
edge-case blindness (empty/boundary inputs), off-by-one at array ends, silent
semantic drift (method dispatch, unknown keys), and accumulation errors (DP tables,
good-suffix preprocessing).

## 3. Bugs found and fixed

| # | Location | Defect | Severity | Fix |
|---|---|---|---|---|
| 1 | `algorithms/approximate_match.py::find_approximate_matches` | Edit-distance branch iterated start positions only over `range(n - m + 1)`. With indels, a valid match can start later (window shorter than pattern). `text='AAAAA', pattern='AA', max_dist=1` missed position 4. | **High** — silently dropped real matches | Iterate `range(n)`; window bounds already clamp to `n - i` |
| 2 | `services/algorithm_service.py::_kmp_search` | Port of the VM's KMP introduced a regression: after `j = lps[j-1]` produced `j == 0`, an extra `i += 1` skipped a text character → missed matches. | **High** — wrong results for KMP searches | Restored original branch structure (`if j != 0: j = lps[j-1] else: i += 1`) |
| 3 | `platform/resource_manager.py::_monitor_lock` | `get_memory_manager()` acquired `_monitor_lock` then called `get_resource_monitor()` which re-acquired the same plain `Lock` → **self-deadlock on first use**. Every `PatternMatchingViewModel()` (and any service touching memory management) hung forever at ~0% CPU. This is what made `test_pattern_matching_properties.py` appear to "run forever". | **Critical** — app deadlock | `threading.Lock` → `threading.RLock` |
| 4 | `ui/viewmodels/pattern_matching_viewmodel.py` export generators | `self.get_state('selected_algorithm', {})` returns the stored value `None` (default only applies to missing keys) → `None.get('id')` → `AttributeError` whenever no algorithm is selected — the common export path. | Medium — export crash | `(self.get_state('selected_algorithm') or {})` at all 3 sites |
| 5 | `algorithms/fasta_reader.py` | `open()` without encoding → platform default (cp1252 on Windows) | Low | `encoding="utf-8"` per project convention |
| 6 | `tests/test_pattern_matching_properties.py` | Called `viewmodel._execute_algorithm`, removed when algorithm dispatch moved to `AlgorithmService` → every hypothesis example raised `AttributeError`, triggering pathological shrink loops | Test-only | Repointed to `algorithm_service.execute_pattern_search` |

## 4. Verified correct (no changes needed)

| Algorithm | Evidence |
|---|---|
| `boyer_moore_bad_char` | 200 examples vs brute-force `str.startswith` scan, DNA + arbitrary unicode alphabets — exact match-list equality |
| `boyer_moore_good_suffix` | Same; the Galil-rule preprocessing table survived exhaustive small-input comparison |
| `build_suffix_array` / `inverse_suffix_array` | Verified as sorted permutation of `range(n)` with `text[sa[i]:] <= text[sa[i+1]:]`, plus ISA roundtrip |
| `suffix_array` search (service) | Binary-search dispatch matches naive scan |
| `kmp` / `naive` (service) | Dispatch matches naive scan on all generated inputs |
| `edit_distance` | Memoized-recursion reference (independent code path), 200 examples |
| `hamming_distance` | Equal-length enforcement + positional diff count |
| `find_approximate_matches` (hamming + edit, post-fix) | Enumerate-every-start-and-window reference, 60 examples |
| `_find_overlap` / `build_overlap_graph` | Returned overlap proven maximal (no longer valid candidate exists); graph edges equal pairwise predicate |
| `gc_percentage`, `complement`, `reverse`, `reverse_complement` | Bounds, involution (`revcomp(revcomp(s)) == s`), per-base mapping |
| `translate` + `CODON_TABLE` | Output length `len//3`, alphabet restricted to table values, all 64 codons present exactly once, Met/Trp/stop uniqueness spot-checks |
| `read_fasta` | Multiline/mixed-case roundtrip, empty-file and invalid-base `ValueError`s |

## 5. Semantic caveats (documented, not bugs)

- **`find_approximate_matches(method=...)`**: any `method != 'hamming'` silently
  uses edit distance. Acceptable today; should raise `ValueError` if a third
  method is ever added.
- **`find_approximate_matches` is O(n · m · d · m·n)** brute force — fine for
  educational-scale inputs (≤ ~10 kb); not suitable for chromosome-scale data.
- **`build_suffix_array` is O(n²) memory** (stores every suffix string). Same
  scale caveat; a prefix-doubling O(n log n) construction is the upgrade path
  if large sequences become a requirement.
- **`_find_overlap` detects suffix→prefix overlaps only.** Containment
  (sequence fully inside another) is not an overlap by this definition —
  standard for overlap-layout-consensus graphs, but callers must know.
- **`gc_percentage` denominator counts only `A/C/G/T`** — ambiguity codes
  (`N`, `R`, …) are excluded from both numerator and denominator; a
  sequence with no ACGT bases reports `0.0`. (Corrected: an earlier draft
  of this note claimed `len(seq)` was the denominator.)
- **`read_fasta._validate_dna` accepts only `ATCG`** — IUPAC ambiguity codes
  (`N`, `R`, `Y`, …) and `U` are rejected. Intentional for the current
  DNA-only scope; revisit if RNA/ambiguous bases enter scope.
- **`translate` silently drops a trailing incomplete codon** and maps
  non-ACGT codons to `X`. Standard-code only (no mitochondrial/start-codon
  semantics).
- **`boyer_moore_*` skip nothing on `pattern > text`** (return `[]`) — correct,
  but note `find_approximate_matches` handles that case differently (still `[]`).

## 6. How to extend (the learning-test contract)

1. New algorithm → add a `naive_*` reference in `test_algorithm_correctness.py`
   written **from the spec, not copied from the implementation**, plus
   `@given` strategies covering empty/boundary/unicode inputs.
2. Changing an algorithm → the property tests are the regression gate; do not
   weaken them to pass (adjust the reference only when the *spec* changes,
   and say so in the commit).
3. New edge case discovered in production → encode it as a `@example(...)` or
   a targeted unit test in the same file, with a comment naming the incident.

## 7. Method note

Per `design-algorithm`: hypotheses were falsifiable equality claims against
independent references; realistic and adversarial (unicode, empty, boundary)
inputs were both tested; every break was traced to root cause before fixing;
fixes were re-verified by re-running the full property suite (Phase 6). The
`RLock` deadlock is the canonical example of why "it worked in the demo" is
not evidence — it only fires on the *second* caller of the singleton path.
