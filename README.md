# Computer-assisted lower bound for the smallest representation of relation algebra 32_65

**Author:** Deepansh Makkar

**Status:** Preprint (not peer reviewed, not submitted to a journal)

**Paper:** [docs/manuscript.pdf](https://github.com/deepanshmakkar/32_65/blob/main/docs/manuscript.pdf) (LaTeX source: [docs/manuscript.tex](docs/manuscript.tex))

## Result

No square representation of the relation algebra 32_65 exists on m points for 26 <= m <= 40, so

    41 <= f(2) <= 1024.

The previously published bounds are 26 <= f(2) <= 1024 (Alm, Levet, Moazami, Montero-Vallejo, Pham, Sexton, Xu, *Algebra Universalis* 2022, arXiv:1911.00620). The upper bound 1024 is their (Z/2Z)^10 construction, rebuilt and re-checked here; it is not new.

This is a finite computation, not a published theorem. It holds under the assumptions listed below.

## What is claimed, and the evidence behind each size

| sizes | evidence | status |
|---|---|---|
| 11-22 | phase 2 encoding with the normal form, CaDiCaL proof replayed by drat-trim, and Glucose; 11-13 also without the normal form, DRAT-verified (`phase2/extra_checks_results.txt`) | one encoding + DRAT |
| 23-38 | phase 1 39-colour (wlog) CNF, CaDiCaL proof replayed by drat-trim (`phase1/results_T2_drat.txt`); 23-34 also the separately implemented phase 2 encoding with CaDiCaL and Glucose; 35-38 the phase 2 encoding with CaDiCaL proof, drat-trim VERIFIED (`phase2/results_T2b.csv`) | two encodings + DRAT |
| 39, 40 | phase 1 encoding with CaDiCaL and Glucose; phase 2 encoding with CaDiCaL, proof replayed by drat-trim | two encodings + DRAT |
| 41 | phase 1 encoding, CaDiCaL + Glucose | two solvers, one encoding |
| 42 | phase 1 encoding, CaDiCaL | single solver |
| 43-45 | phase 1: m = 43 timed out (about 2,400 s cap); phase 2: CaDiCaL and Glucose timed out at 4 h | open |
| abelian Cayley representations | none of order 24-63, 65-72; order 64: 10 of 11 groups excluded, (Z/2)^6 open; cyclic Z/n excluded for 24 <= n <= 84 | single solver |

## Assumptions to check

1. **Definition.** Edge-colourings of K_m in three colours (red = flexible atom; two blues) such that (i) every triangle has a red edge, (ii) for every edge of colour x and every pair (y,z) with a red among x,y,z there is a witness point. Taken from the source paper's Section 2 and its repository; not re-derived from the relation algebra.
2. **Normal form.** All UNSAT results above 22 hold under 39 frozen edge colours (Lemma 1 in `docs/manuscript.tex`, which restates Lemma 14 of the source paper) plus a sound symmetry break (`rowlex`). The forcing step of Lemma 1 is machine-checked on 10 points (test A in `phase2/extra_checks.py`); rowlex is not machine-checked.
3. **Encoding bugs.** Phase 2 re-implements checker and encoding without importing phase 1 code (both share the definition, the 39 frozen colours and the workflow); statuses agree with phase 1 in all 24 cases where both ran, and the two checkers agree on 25,000 random colourings. This reduces, but does not remove, the risk of a shared misreading of the definition. `phase2/extra_checks.py` test C compares the phase 2 encoder with two checkers on 61 relaxed specifications (all colourings at m = 5, 73,200 sampled colourings at m = 6-8): 0 disagreements. It does not cover the normal-form and rowlex clauses or the phase 1 encoder.
4. **DRAT proofs** certify the solver step against the CNF file written by the encoder, not the encoder.

## Layout

- `phase1/`: first implementation (`check.py`, `encode.py`, `lower.py`, `groups.py`), results, log.
- `phase2/`: separately implemented second version (`check2.py`, `encode2.py`, `groups2.py`, `t2.py`, `test2.py`, `extra_checks.py` (tests A, B, C; about five minutes)), results, log, `REPORT.md`.
- `docs/manuscript.tex`: the manuscript (LaTeX source); `docs/manuscript.pdf`: compiled copy.
- `proofs_manifest/`: SHA-256 of the DRAT proofs and CNFs. The proofs (up to 237 MB each) are not in this repository; they can be regenerated with `python phase2/t2.py --certs [--cert-ms ...]`.

## Not included

The source paper's repository (`github.com/algorithmachine/RA-32-of-65`, by the paper's authors) and the paper are needed by `phase1/test_t1.py` and `check.py` (the 1024-point set `32_65-VICTORY.txt`); fetch them from the original sources and place them in `phase1/repo/`. Not redistributed here.

## Requirements

Python 3.13, numpy, python-sat 1.9.dev26 (CaDiCaL 1.9.5, Glucose 4.2.1), drat-trim (version not recorded). Scripts run from their own folder with `python <script>`. The runs were done on one 14-core Windows machine; some solves took hours.

## Quick start

```
pip install numpy python-sat==1.9.dev26
cd phase2
python extra_checks.py        # tests A, B, C; about five minutes
python t2.py --help           # main runs; some sizes take hours
```

DRAT checking needs a `drat-trim` binary at `tools-drat-trim/drat-trim` (`drat-trim.exe` on Windows), in the repository root. Build it from https://github.com/marijnheule/drat-trim. Without it, `extra_checks.py` reports "drat-trim not found" for the proof steps; `t2.py` expects the `.exe` name.

## Citing

If you use this work, cite the preprint:

> Deepansh Makkar. *A computer-assisted lower bound for the smallest representation of relation algebra 32_65.* Preprint, 2026. https://github.com/deepanshmakkar/32_65
