# Algorithm Correctness Verification — GeneStudio Pro

Audit of the `src/genestudio/algorithms/` tier (and the `services/algorithm_service.py`
façade) using the `design-algorithm` method: frame the contract, state falsifiable
hypotheses, cross-check every algorithm against an **independent naive reference**
(a different code path, not a re-implementation of the same logic), diagnose every
break, fix root causes, and keep the checks as permanent learning tests.

**Test suite:** `tests/test_algorithm_correctness.py` (21 property/example tests,
hypothesis-driven, `deadline=None` because per-example cost is VM/service setup,
not the algorithm itself).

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
