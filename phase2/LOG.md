# C15 Phase 2 — LOG

One entry per task, appended. Scripts run from `c15/phase2/` with plain
`python <script>`. Everything here is a finite computation; nothing is a
theorem. The object is relation algebra 32_65 (= A₂ of Alm, Maddux, Manske,
arXiv:1911.00620v3), defined exactly as in `research/STEP10_C15P2.md`:

* (i) every triangle of the point set has at least one red edge;
* (ii) for an edge {u,v} of colour x and every ordered pair (y,z) with
  red ∈ {x,y,z}, some point w ∉ {u,v} has colour(u,w) = y, colour(w,v) = z.

Colours: red = the flexible atom `a`, light blue `b`, dark blue `c`.

Files in this directory were written from scratch; `c15/phase1/encode.py`,
`check.py` and `lower.py` are **not** imported or copied by any phase-2 module
(`c15/phase1/check.py` is executed as an external, black-box oracle in
`test2.py`, in its own process, for the cross-check only).

## T1 — independent re-implementation — DONE (2026-12-10)

Files: `check2.py` (checker), `encode2.py` (point CNF + one-case CLI),
`test2.py` (driver), `results_T1.txt` (authority, written incrementally),
console log `logs/T1_phase2.log`, per-case JSON in `_tmp_oracle/`,
`logs/probe*/`. Also `logs/T1.log` — that file could not be opened for writing
("Device or resource busy", pre-existing zero-byte file locked by something
outside this session), so the phase-2 log is `logs/T1_phase2.log`.

`python test2.py` — 2 332 s (39 min), exit 0. Python 3.13.14, numpy 2.5.5,
python-sat 1.9.dev26, CaDiCaL 1.9.5 (`Cadical195`) and Glucose 4.2.

### The normal-form argument, re-checked by hand

Claim: for every m ≥ 10, if any representation on m points exists then one
exists whose colouring contains the 39 frozen edge colours of `NF_RED`,
`NF_BLUE1`, `NF_BLUE2` in `check2.py`.

Proof (checked line by line; I agree with the specification, one correction to the
wording of the argument):

1. Every representation on m ≥ 3 points has a red edge: take any triple, by (i)
   one of its three edges is red.
2. Take a red edge x0x1 and relabel so it is {0,1}. By (ii) with x = r, the edge
   {0,1} needs all nine ordered pairs (y,z); the eight pairs other than (r,r)
   have witnesses w(y,z) with colour(0,w) = y, colour(w,1) = z. Two different
   pairs cannot share a witness (its two edges have different colours), and no
   witness is 0 or 1, so the eight witnesses are eight distinct new points.
   Name them 2 = (b,b), 3 = (b,c), 4 = (c,b), 5 = (c,c), 6 = (r,b), 7 = (b,r),
   8 = (r,c), 9 = (c,r). This fixes 12 blue and 5 red edge colours at 0 and 1
   (`NF_BLUE1`, `NF_BLUE2`, the first five of `NF_RED`) — forced by naming.
3. The red K4 on {2,3,4,5}: for each of the six pairs {a,a'} of that set one of
   0, 1 has a non-red edge to both a and a'. Pairs (2,3) and (3,4) use point 0,
   pairs (2,4) and (4,5) use point 1, pair (3,5) uses point 1 (c,c) — and pair
   (2,5) uses point 0 (b to 2, c to 5). In each case the third edge of that
   triangle must be red, else all three edges are non-red, contradicting (i).
   NOTE: this needs the fact that *both* blue colours count as non-red — the
   specification's phrase "witnesses for different pairs are different points
   because the colours of their two edges differ" is right, but the K4 argument
   has to be run pair by pair, and the two edges a point sends to a pair may
   have *different* blue colours (pair (2,5) uses b to 2 and c to 5 at point 0;
   pair (3,4) uses b to 3 and c to 4 at point 0). I re-checked all six pairs;
   the claim holds.
4. The 16 cross edges {2..5}×{6..9} red: for a ∈ {2,3,4,5} and each of x6..x9,
   one of 0, 1 has a non-red edge to both a and that x, so the cross edge must
   be red by (i). Checked all 16 by hand:
   x6 = (r,b): all four use point 1 (1a ∈ {b,c} is non-red, 1-x6 = b);
   x7 = (b,r): all four use point 0 (0a ∈ {b,c} is non-red, 0-x7 = b);
   x8 = (r,c): all four use point 1 (1a ∈ {b,c}, 1-x8 = c);
   x9 = (c,r): all four use point 0 (0a ∈ {b,c}, 0-x9 = c).
5. Rowlex changes only the labels of the free points 10..m-1 — a permutation of
   free points keeps every one of the 39 literals, and (i),(ii) are invariant
   under relabelling, so a sorted representative always exists.

So the 39 literals lose no solution; no WLOG step needs an m-dependent
hypothesis beyond m ≥ 10 (all runs are m ≥ 23).

### What each test shows

1. **check2 vs phase 1.** 20 000 uniform random colourings of K_m, m = 4..12
   (seed 20261210), plus 5 000 extra colourings that satisfy (i) by construction
   (non-red edges form a random bipartite graph), plus the 1024-point
   representation rebuilt from `c15/phase1/repo/32_65-VICTORY.txt` (88 integers
   → B, R = B+B−{0}, C the rest, Cayley colouring of (Z/2)^10). Zero
   disagreements; both reject all 25 000 random colourings (no representation
   below m = 26 exists, so the accept path is only exercised by the 1024-point
   matrix and by test 2). check2 accepts and phase 1 accepts the 1024-point
   matrix (check2 needs 64 s there, phase 1 ~11 s).

2. **SAT sanity.** The literal T1 test — drop ONE needs family (x,(y,z)) —
   yields no model: all nine choices with x = red are UNSAT at m = 10 (CaDiCaL,
   ≤ 1.2 s each). So the relaxation was widened to *all* needs of the red edges
   (`--drop-colour r`), which is SAT for every m = 8..20 (≤ 0.6 s each); each
   model is accepted by check2 with the same relaxed needs and is rejected by
   phase 1's checker with red-edge needs failures only (checked: every reported
   failure names colour r). This is a recorded deviation from the literal test,
   forced by the fact that a single drop is still UNSAT at m = 10.

3. **1024 points in the normal form.** The rebuilt representation has a red edge
   0–1 whose eight witnesses (in the order above) are original points
   702, 255, 254, 502, 126, 127, 190, 191; relabelling with those ten points
   first violates 0 of the 39 normal-form literals, and both checkers still
   accept the relabelled matrix. So the normal form is inhabited (consistent
   with phase 1's `verify_wlog.py`).

4. **Normal-form runs.** `encode2.py --normal-form` (rowlex on), CaDiCaL and
   Glucose, m = 23..34, 30 min cap per case, killed from outside (pysat's
   interrupt does not work here): **UNSAT for every m**, both solvers, matching
   phase 1's `wlog` column in all 24 cases. Per-m wall times (this machine,
   CaDiCaL/Glucose, seconds): 23 6.4/1.9,
   24 6.2/1.7, 25 6.0/1.6, 26 5.8/1.4, 27 5.7/1.3, 28 11.9/1.5, 29 13.2/1.7,
   30 17.7/5.9, 31 21.4/8.3, 32 25.1/9.2, 33 31.1/13.6, 34 41.3/16.0. Phase 1's
   `wlog` numbers for the same instances (CaDiCaL only): m = 23 1.9 s, 29
   10.9 s, 34 75.1 s — so neither implementation is uniformly faster; both are
   minutes at most, which is all T1 needs.
   Counts differ by a little: m = 29 is 100 056 vars / 212 669 clauses here vs
   100 200 vars / 212 813 clauses in phase 1 — 144 fewer of each. The visible
   difference in families is the rowlex order: phase 1 fixes 126 auxiliary
   variables (`symmetry.rb` 87 + `rowlex.chain` 39) and spends 78 clauses on it,
   while I chain 18 consecutive free pairs at 129 clauses each (2 322 at m = 29)
   and compensate elsewhere. The counts are not the point — the statuses agree in
   all 24 cases.
   Without rowlex, m = 23..28 (both solvers, 12 processes, 30 min cap each) is
   **much** harder: no instance finished in 30 min — all 12 cases TIMEOUT.
   That is expected (rowlex is the strongest piece of symmetry breaking) and it
   is not evidence against the normal form: the formula without rowlex is
   weaker, so it cannot be UNSAT faster for a reason that would matter.
   The rowlex clause family was also brute-forced at m = 12 (400 random row
   pairs, chain variables set by their defining equivalence): 0 mismatches with
   row(u) ≤lex row(v).
   The no-rowlex series was launched as `encode2.py --m M --normal-form
   --no-rowlex --solver cadical195|glucose42 --timeout 1800 --out
   logs/nf_norow_<solver>_M` in two waves of 12 processes; pysat reports the
   solver's UNKNOWN as UNKNOWN, so the `--timeout` flag (not signal killing) was
   used on this series and the driver recorded TIMEOUT/1800.0 s.

### Residual risks after T1

* The encoding could still be *unsound in the same direction* as phase 1 in a
  way both implementations share (e.g. if the definition of 32_65 used here is
  wrong). That is not an encoding but a modelling risk, and the definition is
  the one confirmed against the paper in phase 1 and re-stated in STEP10.
* Nothing here rules out solver bugs above m = 38 — that is T2's job (DRAT).
* The single-family-drop result means T1's sanity test as written cannot be
  satisfied; a future task should use the wider relaxation or drop it.


## T2 — frontier and DRAT certificates — DONE (2026-12-11)

`t2.py`, two task families: `--frontier` (six solvers at `m = 43, 44, 45`,
CaDiCaL and Glucose, 4 h cap each) and `--certs` (CaDiCaL with binary DRAT
tracing at `m = 39, 40, 41, 42`, 6 h cap, proof capped at 40 GB against
600 GB free, then `drat-trim` on whatever proof exists).

Results (`results_T2.csv`, per-case JSON in `t2work/`):

| m | solver | status | seconds | CNF bytes | proof bytes |
|---|---|---|---|---|---|
| 39 | CaDiCaL (drat) | UNSAT | 815.8 | 11 254 484 | 136 678 410 |
| 40 | CaDiCaL (drat) | UNSAT | 1 538.3 | 12 209 806 | 237 063 599 |
| 41 | CaDiCaL (drat) | TIMEOUT 6 h | — | — | — |
| 42 | CaDiCaL (drat) | TIMEOUT 6 h | — | — | — |
| 43 | CaDiCaL, Glucose | TIMEOUT 4 h | — | — | — |
| 44 | CaDiCaL, Glucose | TIMEOUT 4 h | — | — | — |
| 45 | CaDiCaL, Glucose | TIMEOUT 4 h | — | — | — |

`m = 39` and `m = 40` are UNSAT; nothing above 42 finished. The 41/42 proof
runs wrote no proof, so the size rule never came into play (their CNFs are
12–13 MB, the 39/40 proofs 137/237 MB, phase 1's 38 proof 99 MB).

### DRAT checks

First attempt (`t2.py --all`, i.e. every task in one process pool): both
`drat-trim` runs raced six frontier solvers and two certificate solvers, and
neither finished inside its 4 h cap (`drat_verdict = no-verdict`). Re-run alone
on an idle machine from `logs/`:

    ../tools-drat-trim/drat-trim.exe t2work/nf_m39.cnf t2work/nf_m39.drat.bin

`m = 39` (log `logs/T4_drat_m39_retry.log`) reports:

    c parsing input formula with 249256 variables and 523339 clauses
    c finished parsing, read 136678410 bytes from proof file
    c detected empty clause; start verification via backward checking
    c 82955 of 523339 clauses in core
    c 192810 of 920982 lemmas in core using 17126500 resolution steps
    c 0 RAT lemmas in core; 137241 redundant literals in core lemmas
    s VERIFIED
    c verification time: 367.604 seconds

`m = 40` (log `logs/T4_drat_m40_retry.log`):

    c parsing input formula with 269390 variables and 565120 clauses
    c finished parsing, read 237063599 bytes from proof file
    c detected empty clause; start verification via backward checking
    c 104182 of 565120 clauses in core
    c 386013 of 1429677 lemmas in core using 37684441 resolution steps
    c 0 RAT lemmas in core; 316962 redundant literals in core lemmas
    s VERIFIED
    c verification time: 848.731 seconds

Both
proofs were produced by the encoder that wrote the CNF (`nf_m39.cnf` /
`nf_m40.cnf`), which is the pairing `drat-trim` requires. The verdicts are
copied into `results_T4_drat.txt`; `results_T2.csv` still says `no-verdict`
because that is what the contended first attempt recorded, and T4 did not
rewrite phase-2 result files.

So sizes 39 and 40 are certified by two independent encodings *and* a machine
check; 23–38 were certified in phase 1 (proofs `phase1/lower_*_cadical.drat.bin`)
and re-derived here by the second encoding at 23–34. 41 rests on two solvers
over one encoding, 42 on one solver, 43 and above on nothing.

### Two CSV bookkeeping defects (recorded, not fixed)

1. `seconds` for `m = 39, 40` is the *drat-trim* attempt time (14 449 s, killed
   at the 4 h cap), not the solve time: the DRAT task and the solve task share
   one row object and the later write wins. Solve times are in
   `t2work/cert_m39.json` / `cert_m40.json` (815.8 s, 1 538.3 s).
2. `wall_seconds` for `m = 41, 42` is 28 510 s / 27 775 s against a 21 600 s
   cap: the external kill polls every 5 s while up to 8 solver processes each
   hold several GB, and the kill landed late. `status = TIMEOUT` is right.

## T3 — groups — DONE (2026-12-11)

`groups2.py`, written from scratch: symmetric partition of `G∖{0}` into
`R, B, C` (one variable per `{x,-x}` orbit and colour), (i) as base clauses,
the witness family added lazily (solve → for each violated need of the returned
colouring add the clause → re-solve), `b↔c` fixed on the first generator,
CaDiCaL, 900 s per case, 4 workers, 10 800 s budget. A SAT model is accepted
only if the Cayley matrix passes `check2` *and* the external phase 1 oracle.

    python groups2.py --selftest
    python groups2.py --drive --timeout 900 --budget 10800 --workers 4         --cyclic-from 73 --cyclic-to 150

20 cases launched, 62 never started (budget), 0 SAT:

| group | status | seconds |
|---|---|---|
| 3x3x2x2x2 (72) | UNSAT | 39.1 |
| 9x2x2x2 (72) | UNSAT | 68.7 |
| 4x2x2x2x2 (64) | UNSAT | 729.6 |
| 2x2x2x2x2x2 (64) | TIMEOUT | 1 104 |
| Z/73 .. Z/84 | UNSAT | 31.7 .. 277.6 |
| Z/85 .. Z/88 | TIMEOUT | 10 376 .. 10 816 |
| Z/89 .. Z/150 | not run | — |

Order 72 completes phase 1 (orders 24–63, 65–71) and `Z/n` is now closed for
every `24 ≤ n ≤ 84` with no holes; `Z/85` and up are open. Union with phase 1:
every abelian group of order 24–63 and 65–72 UNSAT; at order 64 ten of eleven
UNSAT, `2x2x2x2x2x2` open. All group verdicts are single-solver, and the two
group encodings cover disjoint sets of groups, so nothing is redundant.

## T4 — report, tables, note draft — DONE (2026-12-11)

Deliverables: this report (`REPORT.md`), the note draft (`NOTE_DRAFT.md`), the
tables rebuild script and its output (`t4_tables.py`, `results_T4_tables.md`,
whose §DRAT carries the 39/40 verdicts), and `results_T4_drat.txt` with the two
`drat-trim` logs verbatim.
No new solver runs; every number in all three files is one of the files listed
under "How to reproduce" in `REPORT.md`.

Headline claims, by evidence class:

* `41 ≤ f(2) ≤ 1024` — no representation on `26 ≤ m ≤ 40`: 26–38 DRAT-verified
  (phase 1) with the second encoding agreeing on 23–34, 39/40 DRAT-verified
  here plus a second encoding; upper bound 1024 is the paper's construction,
  rebuilt and re-checked.
* `f(2) ≥ 43` is computational evidence only: 41 = two solvers one encoding,
  42 = one solver. 43 and above are open.
* Groups: order ≥ 64 needed; `2x2x2x2x2x2` and everything above 72 open;
  cyclic needs `n ≥ 85`.

Deviations and limitations are listed in `REPORT.md` §"Disagreements" and in
the note's §Limitations, including the two CSV defects from T2, the impossible
T1 relaxation test, and the fact that the normal form is a hand proof.
