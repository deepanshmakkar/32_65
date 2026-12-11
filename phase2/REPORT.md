# C15 Phase 2 — report

Phase 2 of the C15 search: a second, independent implementation of the point
encoding for relation algebra 32_65 (= `A₂` of Alm–Levet–Moazami–Montero-Vallejo–
Pham–Sexton–Xu, arXiv:1911.00620v3, Algebra Universalis 2022), a push of the
frontier past phase 1's `m = 42`, DRAT certificates for the sizes above 38, and
the completion of the open abelian/cyclic group cases. The definition is the
one in `research/STEP10_C15P2.md`, restated in `LOG.md`: edges of `K_m` coloured
`r, b, c`, (i) every triangle has a red edge, (ii) every edge of colour `x`
witnesses every ordered pair `(y,z)` with `red ∈ {x,y,z}`.

## Bottom line

**Main statement: `41 ≤ f(2) ≤ 1024`** — no representation of 32_65 on `m`
points for `26 ≤ m ≤ 40`, where 23–38 are DRAT-verified and 39, 40 rest on two
independently written encodings — both solvers on the first, CaDiCaL on the
second — plus DRAT proofs, both now replayed. The upper bound 1024 is the source paper's `(Z/2Z)^10`
construction, rebuilt and re-checked here. Phase 1's 26 ≤ f(2) is improved to
41.

**Computational evidence, not certified: `f(2) ≥ 43`.** `m = 41` is UNSAT under
phase 1's encoding with both solvers; `m = 42` under CaDiCaL alone. Phase 2's
independent encoder timed out on both at a 6 h cap, so neither size reaches the
two-encoding bar.

| claim | sizes | evidence | status |
|---|---|---|---|
| no representation | 23–34 | phase 1 CNF — `wlog` 29–38, `union` 23–28 — (CaDiCaL proof, `drat-trim` VERIFIED, `phase1/results_T2_drat.txt`) **and** phase 2 `encode2` CNF (CaDiCaL and Glucose) | verified by DRAT |
| no representation | 35–38 | phase 1 `wlog` CNF (CaDiCaL proof, `drat-trim` VERIFIED); phase 1 Glucose agrees | verified by DRAT |
| no representation | 39, 40 | phase 1 `wlog` CNF — Glucose and CaDiCaL; phase 2 `encode2` CNF — CaDiCaL; `drat-trim` VERIFIED on the phase 2 proof (367.6 s / 848.7 s) | verified by DRAT |
| no representation | 41 | phase 1 `wlog` CNF, Glucose 1 373.7 s and CaDiCaL 1 967.6 s; phase 2 timed out at 6 h (two solvers) | two solvers, one encoding |
| no representation | 42 | phase 1 `wlog` CNF, CaDiCaL 2 036.1 s; Glucose and phase 2 both timed out | single solver only |
| no representation | 43–45 | 6 runs (`m=43,44,45` × CaDiCaL, Glucose), 4 h cap each | open |
| no abelian Cayley rep. | order 24–63, 65–72 | phase 1 (order ≤ 63, 65–71) and phase 2 (72); CaDiCaL; CEGAR | single solver only |
| no abelian Cayley rep. | order 64 | 10 of 11 groups UNSAT; `2x2x2x2x2x2` open (1 104 s, killed) | single solver only |
| no cyclic rep. | `Z/n`, 24 ≤ n ≤ 84 | phase 1 (`n ≤ 72`) and phase 2 (`n = 73..84`); CaDiCaL | single solver only |

What is *not* claimed: nothing about `m ≥ 43`; nothing about cyclic groups above
84; nothing about group representations of order > 72; and no claim of a
machine-verified normal form (Lemma 1 below is a hand proof).

## The normal form (re-checked, not assumed)

All UNSAT results above 22 are UNSAT *under 39 frozen edge colours*, derived in
`LOG.md` (T1 entry) and in `check2.py`'s header. The derivation was re-checked
by hand in T1 and agrees with the specification's argument, with one correction to
its wording: the red `K₄` on the four blue-blue witnesses and the 16 cross edges
must be argued pair by pair — for a pair of witnesses the two edges a single
point sends to them can have *different* blue colours. Both parts go through
uniformly by choosing one point: with the eight witnesses `2..9` of a red edge
`0–1` named `(b,b), (b,c), (c,b), (c,c), (r,b), (b,r), (r,c), (c,r)`, point `0`
is joined in blue to all of `2,3,4,5`, so every one of their six pairs has a
non-red edge to `0` and therefore a red edge to its partner; and for `a ∈
{2,3,4,5}`, `y ∈ {6,7,8,9}` either point `0` (for `y = 7,9`) or point `1` (for
`y = 6,8`) is joined in blue to both `a` and `y`, so `ay` is red. The 12 blue
literals are a naming choice resolved by the `b↔c` automorphism (phase 1
`verify_aut.py`: `b↔c` fixes `r`, preserves the allowed cycle set and the needs
of `b`/`c`, and the published 1024-point representation survives the exchange).
`rowlex` permutes the free points only. The normal form is inhabited: the
1024-point representation, relabelled with the ten points `0,1,702,255,254,
502,126,127,190,191` first, violates 0 of the 39 literals (`results_T1.txt`,
test 3).

Residual risk: the normal form is not machine-verified as a normal form (nobody
enumerated all representations at a small size). If Lemma 1 is wrong, the UNSAT
results are about the frozen configuration only. That is the same footing the
source paper's own 26 rests on.

## Environment

* python 3.13.14, numpy 2.5.5, python-sat 1.9.dev26
* CaDiCaL 1.9.5 (`Cadical195`, and `Cadical195` with binary DRAT tracing)
* Glucose 4.2.1 (`Glucose42`)
* `drat-trim` (`c15/tools-drat-trim/drat-trim.exe`)
* one Windows machine, 14 cores; every solver call in its own process, killed
  from outside at its cap (`interrupt()` does not work in these builds)

## How to reproduce

Scripts run from `c15/phase2/` with plain `python <script>`. Every results file
is the authority and is written incrementally.

| what | command | cost |
|---|---|---|
| T1 everything | `python test2.py` | 2 332 s |
| T2 frontier | `python t2.py --frontier` | 6 runs × 4 h cap, ~4.2 h wall |
| T2 certificates | `python t2.py --certs` | 2 solves (816 s, 1 538 s) + 2 proof runs (timed out at 6 h) |
| T2 DRAT | `../tools-drat-trim/drat-trim.exe t2work/nf_m39.cnf t2work/nf_m39.drat.bin` (same for `m40`) | 367.6 s / 848.7 s |
| T3 | `python groups2.py --selftest`, then `python groups2.py --drive --timeout 900 --budget 10800 --workers 4 --cyclic-from 73 --cyclic-to 150` | 11 485 s |
| T4 tables | `python t4_tables.py > results_T4_tables.md` | seconds |

The DRAT checks must be run **alone**: the first attempt (`t2.py --all`) ran
them concurrently with six frontier solvers and two certificate solvers and did
not finish inside 4 h (`drat_verdict = no-verdict` for both sizes). Re-run on an
idle machine, `m = 39` verifies in 367.6 s and `m = 40` in 848.7 s
(`results_T4_drat.txt` holds both raw logs).

## T1 — independent re-implementation

Files: `check2.py` (checker written from the definition), `encode2.py` (point
CNF, one case per process), `test2.py` (driver), `results_T1.txt`,
`_tmp_oracle/` (per-case JSON), `logs/T1_phase2.log`. `c15/phase1/encode.py`,
`check.py`, `lower.py` are not imported or copied; phase 1's `check.py` is
executed as an external black-box oracle in its own process, for the
cross-check only.

| test | outcome |
|---|---|
| 1 — 20 000 random colourings `m = 4..12` + 5 000 satisfying (i) by construction, both checkers | 0 disagreements; both reject all 25 000 |
| 1 — 1024-point representation (rebuilt from `phase1/repo/32_65-VICTORY.txt`) | both accept |
| 2 — SAT sanity | see deviation 1 below |
| 3 — normal form inhabited (1024 points relabelled) | 0 of 39 literals violated, both checkers accept |
| 4 — normal-form runs `m = 23..34`, CaDiCaL + Glucose | UNSAT in all 24 cases, matching phase 1 |
| 4 — without rowlex, `m = 23..28`, both solvers | all 12 TIMEOUT at 1 800 s |

Normal-form runs, phase 2 (`encode2.py --normal-form`, rowlex on), seconds:

| m | CaDiCaL | Glucose | vars | clauses | phase 1 (fastest run) |
|---|---|---|---|---|---|
| 23 | 6.4 | 1.9 | 48 696 | 104 811 | 1.3 |
| 24 | 6.2 | 1.7 | 55 606 | 119 384 | 2.4 |
| 25 | 6.0 | 1.6 | 63 140 | 135 245 | 1.5 |
| 26 | 5.8 | 1.4 | 71 325 | 152 449 | 3.7 |
| 27 | 5.7 | 1.3 | 80 188 | 171 051 | 1.2 |
| 28 | 11.9 | 1.5 | 89 756 | 191 106 | 7.0 |
| 29 | 13.2 | 1.7 | 100 056 | 212 669 | 6.0 |
| 30 | 17.7 | 5.9 | 111 115 | 235 795 | 5.1 |
| 31 | 21.4 | 8.3 | 122 960 | 260 539 | 9.4 |
| 32 | 25.1 | 9.2 | 135 618 | 286 956 | 18.3 |
| 33 | 31.1 | 13.6 | 149 116 | 315 101 | 35.9 |
| 34 | 41.3 | 16.0 | 163 481 | 345 029 | 36.2 |

All UNSAT, both solvers, agreeing with phase 1's `wlog` column in all 24 cases.
Neither implementation is uniformly faster. Clause counts differ by a little
(`m = 29`: 100 056 vars / 212 669 clauses here, 100 200 / 212 813 in phase 1)
because the symmetry-breaking families differ — phase 1 fixes 126 auxiliary
variables for its rowlex/`symmetry.rb` families, phase 2 chains 18 consecutive
free pairs at 129 clauses each; the statuses agree everywhere.

Without rowlex the instances are much harder (12/12 TIMEOUT at 30 min), which is
expected: a weaker formula cannot be evidence against the normal form.

The relaxation test as literally specified in STEP10 cannot be satisfied: with
condition (ii) dropped for exactly one `(x,(y,z))` family, all nine choices with
`x = red` are UNSAT at `m = 10` (CaDiCaL, ≤ 1.2 s). The test was widened to
dropping all nine needs families of the red edges (`--drop-colour r`), which is
SAT for every `m = 8..20`; the 13 models are accepted by `check2` under the same
relaxation and rejected by phase 1's checker with red-edge needs failures only.
See deviation 1.

## T2 — frontier and certificates

| m | solver | status | solver seconds | CNF bytes | proof bytes | drat-trim |
|---|---|---|---|---|---|---|
| 39 | CaDiCaL (proof) | UNSAT | 815.8 (encode 1.8) | 11 254 484 | 136 678 410 | VERIFIED, 367.604 s |
| 40 | CaDiCaL (proof) | UNSAT | 1 538.3 (encode 3.9) | 12 209 806 | 237 063 599 | VERIFIED, 848.731 s |
| 41 | CaDiCaL (proof) | TIMEOUT (6 h) | — | — | — | — |
| 42 | CaDiCaL (proof) | TIMEOUT (6 h) | — | — | — | — |
| 43 | CaDiCaL / Glucose | TIMEOUT (4 h) | — | — | — | — |
| 44 | CaDiCaL / Glucose | TIMEOUT (4 h) | — | — | — | — |
| 45 | CaDiCaL / Glucose | TIMEOUT (4 h) | — | — | — | — |

Proof sizes 137 MB (m=39) and 237 MB (m=40) against 600 GB free; phase 1's
m=38 proof was 99 MB and the disk rule allowed 41 and 42 too, but neither
finished inside its 6 h cap, so no proof was written for them.

Two bookkeeping defects in `results_T2.csv`, both from the same cause (a DRAT
task and its solve task share one row object, and the frontier/certificate tasks
share one process pool):

1. for `m = 39, 40` the `seconds` column is the time of the `drat-trim` attempt
   (14 449 s, killed at its 4 h cap), not the solve time; the solve times are
   `t2work/cert_m39.json` (815.8 s) and `cert_m40.json` (1 538.3 s).
2. for `m = 41, 42` the recorded wall times (28 510 s, 27 775 s) exceed the
   21 600 s cap: the driver enforces caps from outside on a 5 s poll while up to
   8 processes hold several GB each, and the kill landed late. The `status`
   (`TIMEOUT`) is unaffected.

## T3 — groups

`groups2.py` (written from scratch): a symmetric partition of `G∖{0}`, one
variable per `{x,-x}` orbit and colour, (i) as base clauses, the witness family
added lazily (CEGAR), `b↔c` fixed on the first generator, CaDiCaL, a SAT model
accepted only if the Cayley matrix passes both `check2` and the external phase 1
oracle. Runs: 4 workers, 900 s per case, 10 800 s budget. 20 cases launched, 62
never started (budget), 0 SAT.

Phase 2 rows: `3x3x2x2x2` UNSAT 39.1 s, `9x2x2x2` UNSAT 68.7 s,
`4x2x2x2x2` UNSAT 729.6 s, `2x2x2x2x2x2` TIMEOUT 1 104 s, `Z/73`..`Z/84` UNSAT
(31.7–277.6 s), `Z/85`..`Z/88` TIMEOUT (10 376–10 816 s), `Z/89`..`Z/150` not
run.

Union with phase 1 (`results_T4_tables.md`, table by order): every abelian group
of order 24–63 and 65–72 is UNSAT; at order 64, 10 of the 11 groups are UNSAT
and `2x2x2x2x2x2` is open; `Z/n` is UNSAT for every `24 ≤ n ≤ 84` (no holes).
So a group representation needs order ≥ 64, with `2x2x2x2x2x2` the only
unsettled group below 73, and a cyclic one needs `n ≥ 85`.

## Disagreements

**None between the two encodings, between the two checkers, or between the two
solvers.** Concretely: 0 disagreements on 25 000 random colourings (test 1); 24
of 24 normal-form runs agree with phase 1 (test 4); the 39 normal-form literals
hold on a relabelled published representation; clause/variable counts differ
between the encodings for the reason given above, and statuses never do.

Deviations and defects, all of them:

1. **T1 test 2 could not be run as specified.** Dropping a single needs family
   leaves the instance UNSAT at `m = 10`, so the required "SAT model that both
   checkers accept" does not exist. Widened to `--drop-colour r` (all red-edge
   needs dropped), SAT at `m = 8..20`, models checked. The literal test is
   impossible, not skipped.
2. T2's CSV column defects above (`seconds` for 39/40; cap overshoot for
   41/42).
3. Nothing above 22 is UNSAT *without* the normal form; see the normal-form
   section.
4. T3 imported one design decision from phase 1 — the `b↔c` symmetry break on
   the first generator — but no code. It is a genuine symmetry (phase 1
   `verify_aut.py`), so the search is complete for the groups it ran.
5. `2x2x2x2x2x2` (order 64) is killed at 1 104 s with no row JSON: the driver
   recorded `TIMEOUT` and the case remains open.

## Files

```
c15/phase2/
  check2.py encode2.py test2.py      T1: checker, encoder, driver
  t2.py t2work/                      T2: driver, CNFs + DRAT proofs (406 MB)
  groups2.py                         T3
  t4_tables.py results_T4_tables.md  T4: tables rebuilt from the result files
                                     (its §DRAT also states the 39/40 verdicts)
  results_T4_drat.txt                T4: raw drat-trim logs for 39 and 40
  results_T1.txt results_T2.csv results_T3.csv
  LOG.md                             one entry per task
  logs/                              per-case console logs (T2_drat_m39_retry.log, ...)
  _tmp_oracle/ _tmp_t3/              per-case JSON
c15/phase1/                          phase 1: first encoding, DRAT proofs for 17..38,
                                     results_T1.txt results_T2.csv results_T3.csv REPORT.md
c15/tools-drat-trim/                 drat-trim (source + exe)
```
