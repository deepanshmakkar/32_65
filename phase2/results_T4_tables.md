## Phase 1 point runs (`../phase1/results_T2.csv`)

| m | variant | solver | seconds | vars | clauses |
|---|---|---|---|---|---|
| 23 | wlog | glucose42 | 1.3 | 48792 | 104907 |
| 24 | wlog | glucose42 | 2.4 | 55710 | 119488 |
| 25 | wlog | cadical195-proof | 1.5 | 63252 | 135357 |
| 26 | wlog | glucose42 | 3.7 | 71445 | 152569 |
| 27 | wlog | glucose42 | 1.2 | 80316 | 171179 |
| 28 | wlog | glucose42 | 7.0 | 89892 | 191242 |
| 29 | wlog | glucose42 | 6.0 | 100200 | 212813 |
| 30 | wlog | glucose42 | 5.1 | 111267 | 235947 |
| 31 | wlog | glucose42 | 9.4 | 123120 | 260699 |
| 32 | wlog | glucose42 | 18.3 | 135786 | 287124 |
| 33 | wlog | glucose42 | 35.9 | 149292 | 315277 |
| 34 | wlog | glucose42 | 36.2 | 163665 | 345213 |
| 35 | wlog | glucose42 | 74.4 | 178932 | 376987 |
| 36 | wlog | cadical195-proof | 199.5 | 195120 | 410654 |
| 37 | wlog | glucose42 | 60.0 | 212256 | 446269 |
| 38 | wlog | glucose42 | 169.8 | 230367 | 483887 |
| 39 | wlog | glucose42 | 668.8 | 249480 | 523563 |
| 40 | wlog | glucose42 | 614.1 | 269622 | 565352 |
| 41 | wlog | glucose42 | 1373.7 | 290820 | 609309 |
| 42 | wlog | cadical195 | 2036.1 | 313101 | 655489 |

UNSAT sizes (phase 1, fastest run per size): 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42

## Phase 2 point runs (`results_T2.csv`)

| m | solver | status | seconds | proof bytes | drat |
|---|---|---|---|---|---|
| 39 | cadical195-proof | UNSAT | 14449.1 | 136678410 | no-verdict |
| 40 | cadical195-proof | UNSAT | 14448.7 | 237063599 | no-verdict |
| 43 | cadical195 | TIMEOUT | 14908.1 | - | - |
| 43 | glucose42 | TIMEOUT | 14908.1 | - | - |
| 44 | cadical195 | TIMEOUT | 14907.6 | - | - |
| 44 | glucose42 | TIMEOUT | 14907.0 | - | - |
| 45 | cadical195 | TIMEOUT | 14905.6 | - | - |
| 45 | glucose42 | TIMEOUT | 14903.4 | - | - |
| 41 | cadical195-proof | TIMEOUT | 28510.3 | - | - |
| 42 | cadical195-proof | TIMEOUT | 27774.7 | - | - |

## DRAT

phase-1 sizes with a VERIFIED drat-trim replay: 17, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38

T4 re-runs of the phase-2 proofs (`results_T4_drat.txt`):

| m | verdict | time |
|---|---|---|
| 39 | VERIFIED | 367.604 s |
| 40 | VERIFIED | 848.731 s |

## Group coverage (union of phase 1 and phase 2 `results_T3.csv`)

| order | abelian groups | UNSAT | not settled |
|---|---|---|---|
| 24 | 3 | 3 | - |
| 25 | 2 | 2 | - |
| 26 | 1 | 1 | - |
| 27 | 3 | 3 | - |
| 28 | 2 | 2 | - |
| 29 | 1 | 1 | - |
| 30 | 1 | 1 | - |
| 31 | 1 | 1 | - |
| 32 | 7 | 7 | - |
| 33 | 1 | 1 | - |
| 34 | 1 | 1 | - |
| 35 | 1 | 1 | - |
| 36 | 4 | 4 | - |
| 37 | 1 | 1 | - |
| 38 | 1 | 1 | - |
| 39 | 1 | 1 | - |
| 40 | 3 | 3 | - |
| 41 | 1 | 1 | - |
| 42 | 1 | 1 | - |
| 43 | 1 | 1 | - |
| 44 | 2 | 2 | - |
| 45 | 2 | 2 | - |
| 46 | 1 | 1 | - |
| 47 | 1 | 1 | - |
| 48 | 5 | 5 | - |
| 49 | 2 | 2 | - |
| 50 | 2 | 2 | - |
| 51 | 1 | 1 | - |
| 52 | 2 | 2 | - |
| 53 | 1 | 1 | - |
| 54 | 3 | 3 | - |
| 55 | 1 | 1 | - |
| 56 | 3 | 3 | - |
| 57 | 1 | 1 | - |
| 58 | 1 | 1 | - |
| 59 | 1 | 1 | - |
| 60 | 2 | 2 | - |
| 61 | 1 | 1 | - |
| 62 | 1 | 1 | - |
| 63 | 2 | 2 | - |
| 64 | 11 | 10 | 2x2x2x2x2x2 |
| 65 | 1 | 1 | - |
| 66 | 1 | 1 | - |
| 67 | 1 | 1 | - |
| 68 | 2 | 2 | - |
| 69 | 1 | 1 | - |
| 70 | 1 | 1 | - |
| 71 | 1 | 1 | - |
| 72 | 6 | 6 | - |

orders with every abelian group UNSAT: 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 65, 66, 67, 68, 69, 70, 71, 72

orders with a gap: 64: 2x2x2x2x2x2

remaining 2-groups: 2x2x2x2x2x2 (order 64)

cyclic Z/n UNSAT: n = 24..84 (61 values), holes inside: none
cyclic Z/n NOT settled: [85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150]
