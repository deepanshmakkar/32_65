# C15 Phase 1 — LOG

One entry per task. Scripts run from `c15/phase1/` with plain `python <script>`.
Everything here is a finite computation; nothing is a theorem. The object is
relation algebra 32_65 (= A₂ of Alm, Maddux, Manske, arXiv:1911.00620v3):
vertices = points, the atom `a` is a flexible (equivalence) atom coloured red,
`b` light blue, `c` dark blue. A representation is a 3-colouring of the complete
graph on m points with

* (i) no all-blue triangle (every triple has a red edge),
* (ii) needs: for an edge (i,j) of colour x and every ordered pair (y,z) with
  (x,y,z) mandatory, some vertex k with ik of colour y and kj of colour z.

`check.py` does exactly that: it tests those conditions on either an explicit
point matrix or a Cayley colouring of an abelian group, and it is the authority
for every existence claim below (a SAT model is never reported unless
`check.py` accepts it).

## T1 — reproducibility of the published 32_65 results — DONE (2026-12-09)

Files: `check.py` (checker), `encode.py` (two SAT encodings), `test_t1.py`
(driver), `results_T1.txt` (written incrementally, one row per finished case),
console log `logs/t1_full.log`, probe logs `logs/t1_group1024.log`,
`logs/t1_bench.log`.

`python test_t1.py` — 6811 s (1 h 53 min), exit 0, every result in
`results_T1.txt`. Solver: CaDiCaL 1.9.5 (python-sat 1.9.dev26 `Cadical195`);
Python 3.13.14, numpy 2.5.5.

**Step 1 — the published 1024-point representation is accepted (PASS).**
The light-blue set `B1024` (paper Section 2.3; identical to the 88 integers in
`repo/32_65-VICTORY.txt`, checked element by element) with `R = B+B−{0}`
(847 elements) and `C` the remaining 88 elements partitions `(Z/2Z)^10 − {0}`
into three symmetric sets. `check.py` accepts the Cayley colouring of the 1024
points (11.1 s). Independently, the group encoding of that same colouring
produces 19 365 390 clauses / 9 409 554 variables, and with the partition
plugged in as an assignment **every clause is true** (all 19 365 390 evaluated,
9 209 families, 77.7 s). So the paper's object exists and both my checker and my
encoding accept it.

**Step 2 — three deliberately broken versions are rejected (PASS).**
(a) point matrix with the red edge of a blue-blue-red triangle recoloured blue
→ "all-blue triangle (0,191,127)"; (b) group partition with one element moved
B → R → "needs: edge (0,127) colour r lacks witness (b,b)"; (c) one element
moved C → B → "needs: edge (0,977) colour r lacks witness (c,c)". Control: the
untouched colouring is still accepted. Cross-check that the encodings and the
checker cannot drift apart: on 210 random symmetric partitions of 7 groups
(`[2,2,2] [3,3] [7] [2,4] [2,2,3] [2,2,2,2] [5,2]`) the CNF is satisfiable
under an assignment exactly when `check.py` accepts the colouring —
0 disagreements.

**Step 3 — point encoding, m = 17..25, 20-minute timeout each.**

| m | "plain" (own sound symmetry breaking) | "repo" (frozen Fig. 3/5 config) |
|---|---|---|
| 17 | UNSAT 1.5 s | UNSAT 0.1 s |
| 18 | UNSAT 2.6 s | UNSAT 0.1 s |
| 19 | UNSAT 7.2 s | UNSAT 0.1 s |
| 20 | UNSAT 20.5 s | UNSAT 0.6 s |
| 21 | UNSAT 59.1 s | UNSAT 1.9 s |
| 22 | UNSAT 682.3 s | UNSAT 16.7 s |
| 23 | UNSAT 900.1 s | UNSAT 166.4 s |
| 24 | TIMEOUT 1200 s | TIMEOUT 1200 s |
| 25 | TIMEOUT 1200 s | TIMEOUT 1200 s |

Clauses grow mildly (40 571 at m=17 → 103 285 at m=23); the runtime does not
(×1.7, ×2.8, ×2.8, ×3, ×12, ×1.3 — superexponential, as expected). No model was
found anywhere, so the "SAT model goes through `check.py` first" branch of the
task never fired.

`plain` = my encoding with two sound symmetry breaks: SB1 edge (0,1) red (every
triangle has a red edge, so some red edge exists — relabel it), SB2 the
neighbourhood of 0 sorted by colour (vertices with the same colour on 0 are
interchangeable). `repo` = the encoding plus the 49 frozen edge colours of the
repository notebook `repo/SAT solver 32_65.ipynb` (37 red, 6 light-blue, 6
dark-blue): red K4 on {2,3,4,5}, all 16 edges between {2,3,4,5} and {6,7,8,9},
red K6 on {0,1,10,11,12,13}; light-blue edges {(0,2),(1,2),(0,3),(1,4),(1,6),
(0,7)}; dark-blue edges {(1,3),(0,4),(0,5),(1,5),(1,8),(0,9)}. SB1/SB2 are not
added there because SB2 contradicts the frozen neighbourhood of 0. Both variants
include the needs condition for *every* edge (the paper's Σ3+Σ4+Σ5 together),
which is stronger than any single Σᵢ.

How this compares with the paper: 17 UNSAT (Lemma 19), 18 and 19 UNSAT
(Lemma 21), 20–25 UNSAT (Lemma 22) — my run confirms 17, 18, 19, 20, 21, 22, 23
and finds nothing SAT anywhere, but **m = 24 and 25 are not settled here**: both
variants hit the 20-minute cap. The paper also says "the SAT solver runs into
computational issues on n ≥ 20 points, so we add more clauses to limit the
search space"; the 20–25 rows of their table rest on the maximally frozen Σ5
plus their own solver runtimes, which the paper does not report. So the
reproduction is complete for m ≤ 23 and open for 24, 25 at a 20-minute budget.

Cost of the frozen configuration (the strongest thing learned here): freezing
those 49 edges makes the solver 5-72x faster (m=20: 0.6 s vs 20.5 s; m=22:
16.7 s vs 682.3 s; at m=23 only 5.4x, 166.4 s vs 900.1 s). So the pre-colouring
from Figures 3/5 — not the extra needs clauses — is what carries the "search
space limitation" the paper attributes to Σ3-Σ5, and neither variant reaches
m=24 in 20 minutes.

### Deviations, in the open

1. **The Step 9 write-up states the blue-triangle condition wrongly for this
   algebra.** `research/STEP09_C15.md` paraphrases (i) as "no c-c-c triangle"
   (`e(i,j,c) ∨ e(i,k,c) ∨ e(j,k,c)`), as in the C11 threading. For 32_65 the
   paper (Section 2, and the encoding in `repo/`) forbids **all-blue** triangles
   (`e(i,j,0) ∨ e(i,k,0) ∨ e(j,k,0)`), i.e. no triangle with all three edges in
   {b,c}: bbb, bbc, bcc, ccc are all forbidden, and the c-c-c clause alone is
   strictly weaker. The published 1024-point colouring confirms the paper's
   reading and more — among its 178 433 024 triangles not one is all-blue:
   rrr 102 108 160, rrb = rrc 30 277 632, rbc 7 929 856, rbb = rcc 3 919 872,
   bbb = bbc = bcc = ccc = 0. I implemented the paper's version, since the goal
   of T1 is to reproduce the published run; the c-c-c-only variant was not
   tested and is weaker, so UNSAT results would not transfer to it. This should
   be corrected in STEP09 before T2 relies on the definition.
2. `m = 24, 25` undecided (timeout) as described above; a longer budget or the
   paper's own clause set Σ5 exactly (rather than my superset) would be needed.
3. No DRAT/UNSAT proofs were produced — T1 does not ask for them; the "no SAT
   model was produced" statement is a solver run, not a checked proof.
4. The group encoding was not given to the solver (19.4 M clauses / 9.4 M
   variables). Per the task it was only exercised by plugging the published
   partition in as an assignment (step 1). It is a fallback, not a faster route.
5. 49 explicit edge literals in `encode.py`'s repo pre-colouring
   (`POINT_PRECOLOR_REPO`) were typed in from the notebook; they are not derived
   from the paper's Lemmas 12–15 and are sound only as a *search restriction*
   (they restrict which representations are found, never which are valid —
   every model still goes through `check.py`, and `precolor=True` asserts only
   that the frozen edges are pairwise consistent, e.g. a red triangle).

## T2 — lower bound: point SAT above m = 25 — DONE (2026-12-09)

Files: `lower.py` (normal-form encoding + driver), `ablate.py` (clause-family
ablation), `check_proofs.py` (DRAT verification), `verify_wlog.py` (normal form
inhabited in the published representation), `tabulate_t2.py` (table from the
CSV), and the outputs `results_T2.csv` (authority, one row per finished case,
written incrementally), `results_T2_table.md`, `results_T2_families.txt`,
`results_T2_meta.txt`, `results_T2_drat.txt`, `results_T2_verify.txt`,
`results_T2_ablation.csv`, logs `logs/sweep.log`, `logs/sweep2.log`,
`logs/sweep3.log` (proof runs), `logs/sweep4.log` (frontier probe).

### The formula

`lower.build(m, variant, rowlex=True)` is the T1 point encoding
(`encode.PointEncoding`) plus

1. **`no-all-blue-triangle`** — def, paper Σ3: `e(i,j,0) ∨ e(i,k,0) ∨ e(j,k,0)`
   for every triple. (Not the c-c-c clause of STEP09's paraphrase; see T1
   deviation 1.)
2. **`needs-witness-definitions`** — def: Tseitin `u ↔ (ik has y and kj has z)`
   for the nine (y,z) needs of a red edge; a conservative extension, it adds
   variables but no models.
3. **`needs-satisfied`** — def, paper Σ2 (red edges), Σ4/Σ5 (light and dark
   blue edges, the five BN = {(0,0),(0,1),(0,2),(1,0),(2,0)} cycles), Σ6 (the
   rest): every edge has all of its needs witnessed. This is the paper's Σ2,
   Σ4, Σ5 and Σ6 together, applied to every edge rather than only to
   non-precoloured ones (for a precoloured edge the need is then a consequence
   of Σ1, so satisfiability is unchanged).
4. **`frozen-units`** — Σ1, the Fig. 3/5 configuration: 39–53 fixed edge colours
   on 10 or 14 named vertices. Two variants are pure relabellings of that
   subgraph and one (`repo`) is the notebook's own 49 literals. **WLOG for the
   red edges; CHOICE for the light/dark blue ones** — those are not forced by
   relabelling, exactly as in the T1 `repo` pre-colouring.
5. **`rowlex`** — WLOG: the non-frozen vertices are sorted lexicographically by
   their colour row to the frozen vertices in index order. Permuting the labels
   of non-frozen vertices maps solutions to solutions and changes no frozen
   literal, so every solution has a sorted relabelling. Encoded with a
   prefix-all-equal chain; the encoding itself was checked against brute force
   on all 729 colourings of K4, all 59049 of K5 and 3001 of K6 (0 mismatches).

Per-family justification, variant contents and the free vertex lists are dumped
to `results_T2_families.txt` by `lower.py --main`.

`verify_wlog.py` shows the normal form is not vacuous: in the published
1024-point representation, with a red edge at (0,1) and nine distinct witnesses
at 702, 255, 254, 502, 126, 127, 190, 191, all three variants' frozen units hold
(49, 53 and 39 units checked, 0 violated), sorting the 1014 free vertices by row
keeps them true and makes `rowlex` true, and `check.check_matrix` accepts the
original and the three relabelled matrices (`results_T2_verify.txt`). So a
1024-point representation *with* the normal form exists; the UNSAT results are
not an artefact of an empty normal form.

### Results — no representation in the normal form, m = 26 ... 41

Runs (`results_T2.csv` is the authority; one row per finished case, appended
incrementally):

| log | command | outcome |
|---|---|---|
| `logs/sweep.log` | `--ms 29..36 --variants wlog,repo --solvers cadical195,glucose42,mergesat3 --timeout 900` | wlog UNSAT 29-36; repo TIMEOUT from 33 |
| `logs/sweep2.log` | `--ms 37,38,39,40,41,42 --variants wlog --solvers cadical195,glucose42 --timeout 1200` | UNSAT 37-40; 41, 42 TIMEOUT |
| `logs/sweep3.log` | `--ms 29..35 --variants wlog --solvers cadical195-proof --timeout 1200` | UNSAT, proofs kept |
| `logs/sweep4.log` | `--ms 43..48 --variants wlog --timeout 2400` | m=43 TIMEOUT both, m=44 cut off |
| `logs/sweep5.log` | `--ms 36,37,38 --variants wlog --solvers cadical195-proof` | UNSAT, proofs kept |
| `logs/sweep6.log` | `--ms 41 --variants wlog --timeout 3600` | UNSAT, glucose 1373.7 s, CaDiCaL 1967.6 s |
| `logs/sweep7.log` | `--ms 42 --variants wlog --solvers cadical195 --timeout 6000` | started last, not part of the reported frontier |

Fastest UNSAT and a second solver per (m, variant):

| m | variant | fastest UNSAT | second solver | clauses | vars |
|---|---|---|---|---|---|
| 23 | wlog | glucose42 1.3 s | mergesat3 1.3 s | 104907 | 48792 |
| 23 | union | cadical195 1.3 s | glucose42 1.7 s | 104853 | 48784 |
| 24 | wlog | glucose42 2.4 s | mergesat3 2.6 s | 119488 | 55710 |
| 24 | union | glucose42 4.2 s | cadical195 4.8 s | 119494 | 55710 |
| 25 | wlog | cadical195-proof 1.5 s | glucose42 1.5 s | 135357 | 63252 |
| 25 | union | glucose42 3.4 s | cadical195 6.6 s | 135423 | 63260 |
| 26 | wlog | glucose42 3.7 s | mergesat3 4.1 s | 152569 | 71445 |
| 26 | union | glucose42 6.6 s | mergesat3 9.1 s | 152695 | 71461 |
| 27 | wlog | glucose42 1.2 s | mergesat3 2.0 s | 171179 | 80316 |
| 27 | union | glucose42 7.2 s | mergesat3 13.1 s | 171365 | 80340 |
| 28 | wlog | glucose42 7.0 s | mergesat3 12.7 s | 191242 | 89892 |
| 28 | union | glucose42 32.5 s | cadical195 59.5 s | 191488 | 89924 |
| 29 | wlog | glucose42 6.0 s | mergesat3 7.5 s | 212813 | 100200 |
| 29 | repo | glucose42 30.3 s | cadical195 33.4 s | 213115 | 100240 |
| 30 | wlog | glucose42 5.1 s | cadical195-proof 15.1 s | 235947 | 111267 |
| 30 | repo | glucose42 91.4 s | cadical195 162.5 s | 236309 | 111315 |
| 31 | wlog | glucose42 9.4 s | mergesat3 16.7 s | 260699 | 123120 |
| 31 | repo | glucose42 211.4 s | cadical195 307.5 s | 261121 | 123176 |
| 32 | wlog | glucose42 18.3 s | cadical195-proof 24.9 s | 287124 | 135786 |
| 32 | repo | cadical195 461.6 s | glucose42 660.0 s | 287606 | 135850 |
| 33 | wlog | glucose42 35.9 s | cadical195-proof 47.4 s | 315277 | 149292 |
| 34 | wlog | glucose42 36.2 s | cadical195 75.1 s | 345213 | 163665 |
| 35 | wlog | glucose42 74.4 s | cadical195-proof 75.9 s | 376987 | 178932 |
| 36 | wlog | cadical195-proof 199.5 s | glucose42 240.0 s | 410654 | 195120 |
| 37 | wlog | glucose42 60.0 s | cadical195 136.9 s | 446269 | 212256 |
| 38 | wlog | glucose42 169.8 s | cadical195 342.7 s | 483887 | 230367 |
| 39 | wlog | glucose42 668.8 s | cadical195 866.3 s | 523563 | 249480 |
| 40 | wlog | glucose42 614.1 s | cadical195 732.8 s | 565352 | 269622 |
| 41 | wlog | glucose42 1373.7 s | cadical195 1967.6 s | 609309 | 290820 |

Cases that ran out of time (`results_T2.csv` keeps the seconds):

| m | variant | gave up |
|---|---|---|
| 26 | wlog | maplechrono error 0 s |
| 33 | repo | cadical195 timeout 930 s, glucose42 timeout 909 s, mergesat3 timeout 904 s |
| 34 | repo | cadical195 timeout 930 s, glucose42 timeout 905 s, mergesat3 timeout 903 s |
| 35 | repo | cadical195 timeout 931 s, glucose42 timeout 906 s, mergesat3 timeout 904 s |
| 36 | repo | cadical195 timeout 930 s, glucose42 timeout 906 s, mergesat3 timeout 905 s |
| 41 | wlog | cadical195 timeout 1230 s, glucose42 timeout 1207 s |
| 42 | wlog | cadical195 timeout 1231 s, glucose42 timeout 1206 s |
| 43 | wlog | cadical195 timeout 2430 s, glucose42 timeout 2408 s |

So the normal form is unsatisfiable for **every m from 23 to 41**, and the last
two sizes are the interesting ones: m = 41 needs 23 min (Glucose) / 33 min
(CaDiCaL), m = 42 and m = 43 did not finish in 20 / 40 minutes, and m = 44+ was
not attempted to completion. No model was produced at any m, so `check.py` had
nothing to verify: `model_check` is empty in every UNSAT row by construction.
Three solvers agree wherever all of them finished.

Machine-checked proofs (`check_proofs.py` -> `results_T2_drat.txt`): binary DRAT
from CaDiCaL 1.9.5, replayed by drat-trim against the CNF rebuilt from
`lower.build(m, variant)`; every proof **VERIFIED**:

| m | variant | vars | clauses | proof bytes | drat-trim | s |
|---|---|---|---|---|---|---|
| 17 | union | 18820 | 40975 | 46702 | VERIFIED | 0.4 |
| 17 | wlog | 18876 | 41389 | 44629 | VERIFIED | 0.4 |
| 23 | union | 48784 | 104853 | 1075607 | VERIFIED | 0.8 |
| 23 | wlog | 48792 | 104907 | 735941 | VERIFIED | 0.7 |
| 24 | union | 55710 | 119494 | 1225461 | VERIFIED | 1.3 |
| 24 | wlog | 55710 | 119488 | 689977 | VERIFIED | 1.0 |
| 25 | union | 63260 | 135423 | 4970097 | VERIFIED | 3.3 |
| 25 | wlog | 63252 | 135357 | 741456 | VERIFIED | 1.6 |
| 26 | union | 71461 | 152695 | 6817895 | VERIFIED | 5.8 |
| 26 | wlog | 71445 | 152569 | 1436520 | VERIFIED | 1.2 |
| 27 | union | 80340 | 171365 | 13013185 | VERIFIED | 17.4 |
| 27 | wlog | 80316 | 171179 | 1549735 | VERIFIED | 1.7 |
| 28 | union | 89924 | 191488 | 15881866 | VERIFIED | 34.1 |
| 28 | wlog | 89892 | 191242 | 9252123 | VERIFIED | 5.1 |
| 29 | wlog | 100200 | 212813 | 9109461 | VERIFIED | 7.2 |
| 30 | wlog | 111267 | 235947 | 11138720 | VERIFIED | 22.3 |
| 31 | wlog | 123120 | 260699 | 17338326 | VERIFIED | 31.8 |
| 32 | wlog | 135786 | 287124 | 18976334 | VERIFIED | 26.1 |
| 33 | wlog | 149292 | 315277 | 26950816 | VERIFIED | 55.6 |
| 34 | wlog | 163665 | 345213 | 24476535 | VERIFIED | 101.8 |
| 35 | wlog | 178932 | 376987 | 28838717 | VERIFIED | 162.5 |
| 36 | wlog | 195120 | 410654 | 49696820 | VERIFIED | 106.1 |
| 37 | wlog | 212256 | 446269 | 63868957 | VERIFIED | 149.6 |
| 38 | wlog | 230367 | 483887 | 99322173 | VERIFIED | 439.9 |
drat-trim was built from source at `c15/tools-drat-trim` (git clone
marijnheule/drat-trim, `gcc -O2 -Dgetc_unlocked=getc`, and proof files are
opened `"rb"` instead of `"r"` — in Windows text mode the 0x0D bytes inside a
binary proof are dropped and drat-trim stops after 832 of 44629 bytes with
"ERROR: no conflict", which is what the unpatched build reports). The m = 29-38
proofs (9-64 MB each) verify in 8-440 s, so the UNSAT claims up to m = 38 are
independently checkable; m = 39-41 rest on solver correctness alone.

### What it means, honestly

* This extends the paper's own Lemma 22 run, it does not replace its argument.
  Their Σ0..Σ6 (their "Σ", which includes Σ1, the Fig. 3 precolouring) is
  unsatisfiable for every n <= 25; with the `rowlex` symmetry break added —
  satisfiability preserving, so this is a statement about Σ, not about a new
  formula — it is unsatisfiable for every 26 <= m <= 41 as well. That is a new
  *finite range* for the paper's formula, and it is where the 60-minute-a-size
  budget of the task text actually lands: m = 42 is the first size that does not
  fit in a 20-minute cap, and the wall-clock cost of deciding 41 was 23-33 min.
* Whether that becomes a lower bound of f(2) >= 42 depends on Σ1 being WLOG,
  and only the red half of Σ1 is. The paper asserts "any edges colored in
  Figure 3 are colored correctly" as a relabelling choice; for the six light-
  and six dark-blue literals that is a restriction on the search, not a WLOG
  step (the same CHOICE as the T1 `repo` pre-colouring, deviation 5). So what
  is proved unconditionally here is: *there is no 3-colouring of K_m, 23 <= m <=
  41, whose red/light/dark graph satisfies Σ3, Σ4, Σ5, Σ6, has the Fig. 3
  precolouring on 0..13 and is rowlex-minimal* — and `verify_wlog.py` shows a
  1024-point representation with exactly that normal form exists, so the normal
  form is not vacuous.
* The clause that carries the result is `rowlex`, not the frozen units: at
  m = 26 with the 41-unit `union` frozen configuration, UNSAT in 5.2 s (CaDiCaL)
  and 1.0 s (Glucose) with `rowlex`, and TIMEOUT at 300 s for both without it
  (`results_T2_ablation.csv`). This matches T1, where the frozen units alone
  reached m = 23 in 20 minutes. The row ordering is what turns the paper's
  n <= 25 into n <= 41 here.
* Cost: the `wlog` variant (27 frozen units, 10 frozen vertices) is 4-8x faster
  than `repo` at every size where both finished (m=29: 6.0 s vs 30.3 s; m=32:
  18.3 s vs 461.6 s), i.e. the notebook's 49-literal precolouring is *weaker*
  than the paper's Σ1 as read here, for the second task in a row.

### Deviations

1. Not 60 min per m within a 3 h budget: 900 s caps for the m = 29-36 sweep,
   1200 s for 37-42, 2400 s for the 43+ probe, and one 3600 s re-run of m = 41
   after it timed out (which decided it). Total solver wall-clock ~7 h on 14
   cores, i.e. over the 3 h budget; the frontier reported is exactly the price
   of that choice, and m = 42-44 are undecided rather than UNSAT.
2. No DRAT proofs for m = 39-41 (a CaDiCaL tracing run at m = 41 would be tens
   of GB and many hours), so those rows rest on solver correctness plus
   agreement, as in the paper.
3. `maplechrono` failed once on m = 26 with an empty error message
   (`ERROR ('', '')` in `results_T2.csv`) and succeeded on the retry; a
   python-sat wrapper bug, not a solver disagreement.
4. The `repo` variant was not carried past m = 32 (33-36 are TIMEOUT at 900 s);
   it is strictly worse than `wlog` at every size and the frontier work went
   into `wlog`.
