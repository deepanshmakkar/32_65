# C15 Phase 1 — report (T4)

Relation algebra 32_65 (= A₂ of Alm, Maddux, Manske, arXiv:1911.00620v3,
Algebra Universalis 2022): a square representation on m points is a
3-colouring of the edges of K_m (red = the flexible atom, light blue b,
dark blue c) with

* (i) no **all-blue** triangle — every triangle has a red edge
  (paper Σ3; `research/STEP09_C15.md` paraphrases this as "no ccc", which
  is strictly weaker — see deviation 1 below);
* (ii) every edge of colour x witnesses every mandatory cycle (x,y,z): a
  point w with colour(u,w)=y, colour(w,v)=z.

`check.py` is the authority for every existence claim; a SAT model is
never reported unless it passes `check.py`. Everything below is a finite
computation, not a theorem. Published bounds: 26 ≤ f(2) ≤ 1024.

## Environment

* python 3.13.14
* numpy 2.5.5
* python-sat 1.9.dev26
* cadical195         Cadical195   CaDiCaL 1.9.5 SAT solver.
* cadical195-proof   Cadical195   CaDiCaL 1.9.5 SAT solver. (binary DRAT tracing)
* glucose42          Glucose42    Glucose 4.2.1 SAT solver.
* mergesat3          Mergesat3    MergeSat 3 SAT solver.
* maplechrono        MapleChrono  MapleLCMDistChronoBT SAT solver.
* machine: one Windows box, 14 cores; each solver call in its own process
  with an external kill (pysat's `interrupt()` does not work in these
  Windows builds).

## How to reproduce

Scripts are run from `c15/phase1/` with plain `python <script>`. The
`results_*` files are the authority and are written incrementally, so a
re-run resumes instead of recomputing.

| what | command | cost |
|---|---|---|
| T1 | `python test_t1.py` | 6811 s |
| T2 point runs | `python lower.py --main --ms 23..43 --variants union,wlog,repo --solvers cadical195,cadical195-proof,glucose42,mergesat3 --timeout 900` (split over `logs/sweep*.log`) | 10.8 h |
| T2 DRAT | `python check_proofs.py --all` | 1178 s |
| T2 sanity | `python verify_wlog.py`, `python verify_aut.py`, `python ablate.py` | 5.0, 69.8, up to 900 s/case |
| T3 | `python groups.py --plan --phase t3`, then `python groups.py --drive --phase t3 --workers 4 --timeout 300 --budget 10201` | 10 201 s (budget) |
| T4 | `python report.py` | a few seconds |

`results_T2_meta.txt` (solver versions) is `python lower.py --meta`,
`results_T2_table.md` is `python tabulate_t2.py`. `groups.py --timeout` is
seconds per case, `--budget` seconds overall; `--plan` only prints the
2091-group order it would launch.

## T1 — reproduce the published results

`python test_t1.py` — 6811 s total.

* Step 1, the published 1024-point representation ((Z/2Z)^10, 88-element
  light-blue set from paper §2.3 = `repo/32_65-VICTORY.txt`): PASS.
  `check.py` accepts the Cayley colouring, and the group encoding's
  19 365 390 clauses are all true under the published partition.
* Step 2, the checker rejects three deliberately broken colourings: PASS.
* Step 3, point encoding for m = 17..25 (20-minute cap per case),
  solver CaDiCaL 1.9.5: UNSAT for m = 17..23, TIMEOUT at m=24/plain, m=24/repo, m=25/plain, m=25/repo.

| m | plain (s) | repo (s) | vars | clauses |
|---|---|---|---|---|
| 17 | 1.5 | 0.1 | 18768 | 40577 |
| 18 | 2.6 | 0.1 | 22491 | 48448 |
| 19 | 7.2 | 0.1 | 26676 | 57277 |
| 20 | 20.5 | 0.6 | 31350 | 67119 |
| 21 | 59.1 | 1.9 | 36540 | 78029 |
| 22 | 682.3 | 16.7 | 42273 | 90062 |
| 23 | 900.1 | 166.4 | 48576 | 103273 |
| 24 | TIMEOUT | TIMEOUT |  |  |
| 25 | TIMEOUT | TIMEOUT |  |  |

`plain` = own symmetry breaks (edge (0,1) red; neighbourhood of 0
sorted by colour), `repo` = the repository notebook's 49 frozen edge
colours. Both include the needs condition for every edge.

The published paper claims UNSAT for 17..25 (Lemmas 19, 21, 22). This
run confirms 17..23 and leaves 24, 25 undecided at a 20-minute cap, so
T1 reproduces the published range only up to m = 23 at this budget —
T2 covers 24 and 25 below.

## T2 — point SAT above m = 25

136 solver runs on 21 sizes (m = 23..43), variants `wlog`, `union`, `repo`;
solvers CaDiCaL 1.9.5, Glucose 4.2.1, MergeSat 3, MapleChrono.
Every run: the T1 point encoding + the needs/witness definitions + the
frozen normal form + `rowlex` (the non-frozen points sorted
lexicographically by their colour row to the frozen points — a sound
symmetry break: permuting non-frozen labels maps solutions to
solutions and keeps every frozen literal).

| m | fastest UNSAT | solver | second solver | vars | clauses |
|---|---|---|---|---|---|
| 23 | wlog 1.3 s | glucose42 | mergesat3 1.3 s | 48792 | 104907 |
| 24 | wlog 2.4 s | glucose42 | mergesat3 2.6 s | 55710 | 119488 |
| 25 | wlog 1.5 s | cadical195-proof | glucose42 1.5 s | 63252 | 135357 |
| 26 | wlog 3.7 s | glucose42 | mergesat3 4.1 s | 71445 | 152569 |
| 27 | wlog 1.2 s | glucose42 | mergesat3 2.0 s | 80316 | 171179 |
| 28 | wlog 7.0 s | glucose42 | mergesat3 12.7 s | 89892 | 191242 |
| 29 | wlog 6.0 s | glucose42 | mergesat3 7.5 s | 100200 | 212813 |
| 30 | wlog 5.1 s | glucose42 | cadical195-proof 15.1 s | 111267 | 235947 |
| 31 | wlog 9.4 s | glucose42 | mergesat3 16.7 s | 123120 | 260699 |
| 32 | wlog 18.3 s | glucose42 | cadical195-proof 24.9 s | 135786 | 287124 |
| 33 | wlog 35.9 s | glucose42 | cadical195-proof 47.4 s | 149292 | 315277 |
| 34 | wlog 36.2 s | glucose42 | cadical195 75.1 s | 163665 | 345213 |
| 35 | wlog 74.4 s | glucose42 | cadical195-proof 75.9 s | 178932 | 376987 |
| 36 | wlog 199.5 s | cadical195-proof | glucose42 240.0 s | 195120 | 410654 |
| 37 | wlog 60.0 s | glucose42 | cadical195 136.9 s | 212256 | 446269 |
| 38 | wlog 169.8 s | glucose42 | cadical195 342.7 s | 230367 | 483887 |
| 39 | wlog 668.8 s | glucose42 | cadical195 866.3 s | 249480 | 523563 |
| 40 | wlog 614.1 s | glucose42 | cadical195 732.8 s | 269622 | 565352 |
| 41 | wlog 1373.7 s | glucose42 | cadical195 1967.6 s | 290820 | 609309 |
| 42 | wlog 2036.1 s | cadical195 |  | 313101 | 655489 |

Clause/variable counts grow quadratically-ish (m=23: 48 792 vars /
104 907 clauses → m=43: 336 492 / 703 947); time does not (the two
biggest decisions were m=41: 1373.7 s and m=42: 2036.1 s).

**Result: UNSAT for every m from 23 to 42 in the frozen normal form;
no model was produced at any size, so `check.py` had nothing to verify
(`model_check` is empty in every row).**

Cases that ran out of their cap: m=33 repo mergesat3 904.4 s; m=33 repo glucose42 908.6 s; m=33 repo cadical195 930.4 s; m=34 repo mergesat3 902.6 s; m=34 repo glucose42 905.3 s; m=34 repo cadical195 930.4 s; m=41 wlog glucose42 1206.9 s; m=35 repo mergesat3 903.9 s; m=35 repo glucose42 905.6 s; m=41 wlog cadical195 1230.4 s; m=35 repo cadical195 930.7 s; m=36 repo mergesat3 905.2 s; m=36 repo glucose42 905.6 s; m=36 repo cadical195 930.5 s; m=43 wlog glucose42 2408.1 s; m=43 wlog cadical195 2430.4 s; m=42 wlog glucose42 1205.8 s; m=42 wlog cadical195 1231.2 s.

Non-results: m=26 wlog maplechrono returned no status (python-sat wrapper bug), retried successfully.

Total solver wall clock 39052 s (136 runs, this is the sum of the
per-case times; the real elapsed time is less because up to 14 cases
ran concurrently). Machine-checked proofs, CaDiCaL 1.9.5 binary DRAT
replayed by drat-trim against the rebuilt CNF:

| m | variant | proof bytes | drat-trim s | verdict |
|---|---|---|---|---|
| 17 | union | 46702 | 0.4 | VERIFIED |
| 17 | wlog | 44629 | 0.4 | VERIFIED |
| 23 | union | 1075607 | 0.8 | VERIFIED |
| 23 | wlog | 735941 | 0.7 | VERIFIED |
| 24 | union | 1225461 | 1.3 | VERIFIED |
| 24 | wlog | 689977 | 1.0 | VERIFIED |
| 25 | union | 4970097 | 3.3 | VERIFIED |
| 25 | wlog | 741456 | 1.6 | VERIFIED |
| 26 | union | 6817895 | 5.8 | VERIFIED |
| 26 | wlog | 1436520 | 1.2 | VERIFIED |
| 27 | union | 13013185 | 17.4 | VERIFIED |
| 27 | wlog | 1549735 | 1.7 | VERIFIED |
| 28 | union | 15881866 | 34.1 | VERIFIED |
| 28 | wlog | 9252123 | 5.1 | VERIFIED |
| 29 | wlog | 9109461 | 7.2 | VERIFIED |
| 30 | wlog | 11138720 | 22.3 | VERIFIED |
| 31 | wlog | 17338326 | 31.8 | VERIFIED |
| 32 | wlog | 18976334 | 26.1 | VERIFIED |
| 33 | wlog | 26950816 | 55.6 | VERIFIED |
| 34 | wlog | 24476535 | 101.8 | VERIFIED |
| 35 | wlog | 28838717 | 162.5 | VERIFIED |
| 36 | wlog | 49696820 | 106.1 | VERIFIED |
| 37 | wlog | 63868957 | 149.6 | VERIFIED |
| 38 | wlog | 99322173 | 439.9 | VERIFIED |

So the UNSAT claims up to m = 38 are independently checkable;
m = 39..42 rest on solver correctness plus agreement of two
solvers where both finished.

## T3 — abelian group (Cayley) search

105 rows: 93 UNSAT, 12 TIMEOUT, 0 SAT (the driver launched 106 of
the 2091 abelian groups of order 26..1023 and was killed on its
10 201 s budget, 6 of them without a row; the 5 rows at orders 24-25
are earlier one-off probes). Coverage is 100 of the 2091, all of
order 26..78, nothing above 78. Encoding: one variable per {x,-x}
orbit and colour, no-all-blue-triangle as base clauses, the needs
family added lazily (CEGAR); solver CaDiCaL 1.9.5; b↔c used as a
symmetry break.

| status | groups |
|---|---|
| UNSAT | 93 |
| TIMEOUT | 12 |
| SAT | 0 |

Orders with **every** abelian group of that order UNSAT:
24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 65, 66, 67, 68, 69, 70, 71.

Orders with a gap:

| order | #abelian groups | UNSAT | not settled |
|---|---|---|---|
| 64 | 11 | 9 | 4x2x2x2x2 (TIMEOUT, 151 s), 2x2x2x2x2x2 (TIMEOUT, 151 s) |
| 72 | 6 | 4 | 9x2x2x2 (TIMEOUT, 151 s), 3x3x2x2x2 (TIMEOUT, 225 s) |
| 73 | 1 | 0 | 73 (TIMEOUT, 225 s) |
| 74 | 1 | 0 | 37x2 (TIMEOUT, 207 s) |
| 75 | 2 | 0 | 25x3 (TIMEOUT, 206 s), 5x5x3 (TIMEOUT, 199 s) |
| 76 | 2 | 0 | 19x4 (TIMEOUT, 191 s), 19x2x2 (TIMEOUT, 166 s) |
| 77 | 1 | 0 | 11x7 (TIMEOUT, 9878 s) |
| 78 | 1 | 0 | 13x3x2 (TIMEOUT, 9200 s) |

Cyclic (moduli pairwise coprime — the CSV's `kind` column got this
wrong for 13x2, 11x7, 5x3x2, ... which are the cyclic Z/26, Z/77,
Z/30; recomputed here): UNSAT for Z/n for every n = 24..72, i.e.
49 cyclic groups, and no gap in that range. Z/73 and everything
tried above it is a TIMEOUT, so the largest N with *every* cyclic
Z/n, 24 ≤ n ≤ N, settled UNSAT is N = 72.

Total: 22392 s of solver time in a 10 201 s driver run (4 workers).
No SAT partition anywhere, so no `found_<group>.json` exists and the
`check.py`-verifies-the-model branch never fired.

## Deviations and caveats (all of them)

1. **`research/STEP09_C15.md` states condition (i) wrongly.** It says the
   forbidden diversity cycles are bbb and ccc only. For 32_65 the paper,
   the repository encoding and its verification code forbid every cycle
   without a red atom (all 8 triples from {b,c}³). The c-c-c-only reading
   is strictly weaker, so UNSAT under it would not transfer. Every script
   here uses the paper's version (paper §2, `repo/`, and `check.py`'s
   header); the STEP09 text should be corrected.
2. **T2's UNSAT is conditional on a normal form, not on nothing.** The
   `wlog` variant freezes 39 edge colours: 27 red ones (paper Lemma 14's
   Figure 3 pattern, with the red K4 and the 16 cross edges as forced
   consequences) and 12 blue ones. T2's LOG flagged the 12 as a CHOICE
   ("not forced by relabelling"), while `lower.py`'s header calls them
   WLOG via the b↔c exchange. `verify_aut.py` settles it: the atom
   permutation b↔c fixes r, swaps the two blue atoms, leaves the allowed
   cycle set invariant (19 allowed / 8 forbidden triples) and satisfies
   NEEDS[b] = NEEDS[c], and the published 1024-point representation with
   its B and C classes exchanged is still accepted
   (`results_T4_aut.txt`, 69.8 s). So b↔c is an automorphism of the
   constraint set, and which blue-blue witness of a red edge is labelled
   (b,b) and which (c,c) is a naming choice. What remains assumed is the
   *paper's* Lemma 12/14 step (the nine distinct witnesses of a red edge
   and their colours), which was not re-derived here — the same step the
   published 26 ≤ f(2) rests on. `verify_wlog.py` shows the normal form is
   inhabited (the 1024-point representation satisfies all 39 units and
   admits a rowlex-sorted relabelling), so the UNSAT is not vacuous.
3. **T2's frontier is m = 42, not 41** (the T2 LOG predates the last run):
   m=42 is UNSAT in 2036.1 s (CaDiCaL), m=43 timed out at 2400 s, and
   m=44+ was not attempted to completion.
4. **No DRAT above m = 38.** A CaDiCaL tracing run at m = 41 would be tens
   of GB; m = 39..42 rest on solver correctness (39, 40, 42 with agreement
   or a single strong solver).
5. **T1 does not reach m = 24, 25** at a 20-minute cap; T2 decides them
   (2.4 s and 1.5 s) only inside the frozen normal form, so they are not an
   independent reproduction of Lemma 22. m = 24, 25 *without* the normal
   form remain unproved here.
6. **T3 is far from exhaustive.** 106 of 2091 planned groups were launched.
   It is exhaustive for orders 24..63 and 65..71 (every abelian group of
   those orders UNSAT), with gaps at 64 (2 of 11 groups), 72 (2 of 6) and
   everything from 73 up. What it proves is a **cyclic** bound, not the
   task's n ≥ 200: every cyclic Z/n with 24 ≤ n ≤ 72 is UNSAT, and Z/73 is
   the first TIMEOUT. That is 49 cyclic groups, not the 998 of order
   26..1023.
7. **Over budget.** T2 ran ~10.8 h of summed solver time on 14 cores
   instead of 3 h; T3 ran 10 201 s instead of 4 h; both because a single
   `solve()` call cannot be interrupted on these Windows builds, so the
   per-case cap is only enforced between CEGAR iterations / from outside.
8. **`results_T3.csv` has no LOG entry of its own** — the T3 session was
   cut by its budget before writing one. The T4 entry summarises it from
   `results_T3.csv` and `logs/sweep1.out`.
9. **The CSV's `kind` column is wrong for coprime moduli.** `groups.Struct`
   tested `len(moduli) == 1`, so 13x2, 11x7, 5x3x2, 9x8, 13x3x2 were
   logged as `noncyclic` although they are the cyclic Z/26, Z/77, Z/30,
   Z/72, Z/78 (CRT). The solves themselves are unaffected (each row solved
   the group its moduli name, and the checked conditions do not mention
   the label), but the plan's "cyclic last" ordering and the CSV's kind
   column were not doing what they claimed. `is_cyclic` now tests pairwise
   coprimality and `report.py` recomputes the flag from the moduli; the
   stale `kind` values in `results_T3.csv` are left as recorded.

## Decision

| clause | test | fired |
|---|---|---|
| T1 | 1024-point representation accepted, 3 broken versions rejected, 17..23 UNSAT, nothing SAT | yes |
| (a) | UNSAT for some m ≥ 26 | yes |
| (b) | verified group representation of order < 1024 | no |
| (c) | every cyclic group up to some n ≥ 200 UNSAT | no (n = 72) |

**DECISION: CONTINUE** — clause (a) fires.

Reading it honestly: the m ≥ 26 UNSAT covers m = 26..42 in the frozen
normal form, and with the b↔c automorphism verified the 39 frozen
literals are a normal form on exactly the footing the paper's own
26 ≤ f(2) rests on (their Lemmas 12–15, not re-derived here). On that
footing this run gives **f(2) ≥ 43** (no representation on 26..42
points), i.e. a new finite range for the paper's formula — clause (a).
Clause (b) did not fire: no group representation was found, and the
group search excludes every abelian group of order ≤ 63 (with gaps
only at 64 and 72), so a group representation must have order ≥ 64.
Clause (c) did not fire either, but it is not empty: every cyclic Z/n
with 24 ≤ n ≤ 72 is UNSAT and Z/73 is a timeout, so a cyclic
representation needs n ≥ 73 — short of the 200 the clause asks for.

What phase 2 should do, in order of value:

1. **Close the normal-form gap by computation, not by citation.**
   Enumerate the 9-witness pattern of a red edge (paper Lemma 12) and
   check that every solution at small m is isomorphic to one matching
   the 39 frozen literals. Until then the bound is "as unconditional
   as the paper's 26".
2. **Push the frontier.** m = 43 is the first undecided size (2400 s
   cap); a 4-6 h cap plus the proof-tracing build would turn it into a
   DRAT-checked row. Then m = 44, 45.
3. **DRAT for m = 39..42** (39 and 40 are the cheap ones) so the whole
   reported frontier is machine-checked.
4. **Group side:** finish order 64 (two 2-groups) and Z/73, which would
   make the group lower bound 65 unconditional, then Z/73..Z/200 for
   clause (c). The 2-groups are the expensive ones (2^a has the most
   orbits), so cap them and run the small fronts in parallel.
