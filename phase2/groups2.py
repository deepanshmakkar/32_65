"""T3 (phase 2) -- abelian-group (Cayley) search for representations of 32_65.

Written from scratch in `c15/phase2/`; nothing from `c15/phase1/` is imported or
copied.  `c15/phase2/check2.py` is the verifier; `c15/phase1/check.py` is only
ever executed as an external black-box oracle (subprocess, `check_matrix`) for
the two-checker requirement of T3.

Setting
-------
A group representation over an abelian group G = Z/m1 x ... x Z/mr is a
symmetric partition of G\\{0} into R, B, C (x in S iff -x in S).  The Cayley
colouring col(x) = class of x of the complete graph on G is a representation
iff, for every x != 0 of colour X and every needed ordered pair (Y,Z):

    witness: some y, y != 0, y != x, with col(y) = Y and col(x-y) = Z
             (w = u+y gives col(u,w)=col(y), col(w,v)=col(v-(u+y))=col(x-y);
              y != 0 and y != x is exactly w != u, w != v)

and (i) no triangle is all-non-red.  Triangles (u, u+a, u+b), a != b, have edge
colours (a, b, b-a) = (x, y, x+y) under x=a, y=b-a, so condition (i) is the
family  (R_x or R_y or R_{x+y})  over x != y, x+y != 0  (the x = y case is the
triangle u, u+x, u+2x, so the loop must include y = x).

Needed pairs are read off `check2.pairs_needed`, so the definition has one
source of truth: red needs all 9 pairs, each blue needs the 5 pairs containing
red.

Design (same practical design as the phase-1 code, independently written):
* one variable per (orbit of x -> -x, colour), 3*P variables;
* base CNF: exactly one colour per orbit, no-all-non-red-triangle clauses
  deduplicated by orbit triples (sound because classes are symmetric), and the
  free WLOG (b <-> c is an automorphism of the constraint set, so the orbit of
  the first generator may be red or light blue);
* the witness family is added LAZILY (CEGAR): solve, read the colouring, add
  one clause with Tseitin auxiliaries per violated (x,X,Y,Z).  Only orbit
  representatives x are needed: y -> -y maps the witness set of (x,Y,Z) onto
  that of (-x,Y,Z), so the two families are equivalent.
* a SAT model is accepted only if the Cayley matrix passes BOTH check2 and the
  external phase-1 oracle; then `found_<group>.json` is written.

Every child process is killed by the driver from outside at its cap: pysat's
interrupt() does not work on this Windows machine (phase 1 probe).

Usage (from c15/phase2/):
  python groups2.py --selftest
  python groups2.py --one 4x2x2x2x2 --timeout 900
  python groups2.py --one 73 --timeout 900 --append-csv
  python groups2.py --drive --timeout 900 --budget 10800 --workers 4
"""
import argparse
import csv
import itertools
import json
import os
import subprocess
import sys
import time
from math import gcd

import numpy as np

import check2

RED, B1, B2 = 0, 1, 2
NEEDS = {X: check2.pairs_needed(X) for X in (RED, B1, B2)}
HERE = os.path.dirname(os.path.abspath(__file__))
PHASE1 = os.path.join(os.path.dirname(HERE), "phase1")
CHECK1 = os.path.join(PHASE1, "check.py")
WORK = os.path.join(HERE, "_tmp_t3")
CSV = os.path.join(HERE, "results_T3.csv")
FIELDS = ["group", "order", "kind", "phase", "status", "seconds", "solver",
          "clauses", "vars", "aux", "iterations", "model_check", "note"]

ORACLE_SRC = r"""
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("p1check", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
mats = json.load(open(sys.argv[2]))
out = []
for mat in mats:
    ok, fails = mod.check_matrix(mat)
    out.append([bool(ok), [str(f) for f in list(fails)[:3]]])
json.dump(out, open(sys.argv[3], "w"))
"""


# --------------------------------------------------------------- group data
class Group(object):
    """G = prod Z/m_i, elements in lexicographic order, index 0 = identity."""

    def __init__(self, moduli):
        self.moduli = tuple(int(m) for m in moduli)
        self.els = list(itertools.product(*[range(m) for m in self.moduli]))
        self.n = len(self.els)
        self.idx = {e: i for i, e in enumerate(self.els)}
        n = self.n

        def add(a, b):
            return tuple((x + y) % m for x, y, m in zip(a, b, self.moduli))

        zero = tuple(0 for _ in self.moduli)
        self.zero = self.idx[zero]
        self.neg = np.array([self.idx[tuple((-x) % m for x, m in
                                           zip(e, self.moduli))]
                             for e in self.els], dtype=np.int32)
        addt = np.zeros((n, n), dtype=np.int32)
        for i in range(n):
            ei = self.els[i]
            for j in range(n):
                addt[i, j] = self.idx[add(ei, self.els[j])]
        self.addt = addt
        self.subt = addt[:, self.neg]          # subt[x, y] = x - y
        # orbits of x -> -x on G\{0}: colour classes are symmetric
        self.orb = -np.ones(n, dtype=np.int32)
        self.orbs = []
        for i in range(n):
            if i == self.zero or self.orb[i] >= 0:
                continue
            j = int(self.neg[i])
            members = [i] if j == i else [i, j]
            p = len(self.orbs)
            self.orbs.append(sorted(members))
            for m in members:
                self.orb[m] = p
        self.P = len(self.orbs)
        self.reps = [o[0] for o in self.orbs]

    def name(self):
        return "x".join(str(m) for m in self.moduli)

    def order(self):
        return self.n

    def is_cyclic(self):
        # the moduli are prime powers, so cyclic <=> pairwise coprime (CRT)
        return all(gcd(a, b) == 1
                   for i, a in enumerate(self.moduli)
                   for b in self.moduli[i + 1:])

    def first_generator(self):
        """element index used by the b/c WLOG clause"""
        if len(self.moduli) == 1:
            return 1
        e = [0] * len(self.moduli)
        e[0] = 1
        return self.idx[tuple(e)]

    def col_name(self):
        return self.name()


def v(orb, c):
    return 1 + 3 * orb + c


def colouring_from_model(G, model):
    pos = set(l for l in model if l > 0)
    col = np.zeros(G.n, dtype=np.int8)
    for p, members in enumerate(G.orbs):
        got = -1
        for c in (RED, B1, B2):
            if v(p, c) in pos:
                got = c
                break
        if got < 0:                     # only on a broken model
            got = RED
        for m in members:
            col[m] = got
    return col


def partition_of(G, col):
    R = [G.els[i] for i in range(G.n) if i and col[i] == RED]
    B = [G.els[i] for i in range(G.n) if i and col[i] == B1]
    C = [G.els[i] for i in range(G.n) if i and col[i] == B2]
    return R, B, C


def matrix_of(G, col):
    """Cayley matrix: mat[i][j] = colour of edge {e_i, e_j} = col(e_j - e_i)."""
    m = G.n
    mat = [[-1] * m for _ in range(m)]
    subt = G.subt
    col = col.tolist()
    for i in range(m):
        row = mat[i]
        for j in range(m):
            if i != j:
                row[j] = col[int(subt[j, i])]
    return mat


# ---------------------------------------------------------------- families
def base_clauses(G, wlog=True):
    """exactly-one per orbit + no-all-non-red triangle (+ free b/c WLOG)."""
    for p in range(G.P):
        yield [v(p, RED), v(p, B1), v(p, B2)]
        yield [-v(p, RED), -v(p, B1)]
        yield [-v(p, RED), -v(p, B2)]
        yield [-v(p, B1), -v(p, B2)]
    if wlog:
        g = G.first_generator()
        # swapping b and c is an automorphism of the constraint set
        yield [v(int(G.orb[g]), RED), v(int(G.orb[g]), B1)]
    addt, orb = G.addt, G.orb
    seen = set()
    n = G.n
    for x in range(1, n):
        row = addt[x]
        for y in range(x, n):
            z = int(row[y])
            if z == 0:                 # u, u+x, u+y degenerate
                continue
            key = tuple(sorted((int(orb[x]), int(orb[y]), int(orb[z]))))
            if key in seen:
                continue
            seen.add(key)
            yield [v(int(orb[x]), RED), v(int(orb[y]), RED),
                   v(int(orb[z]), RED)]


def need_clauses(G, x, X, Y, Z, next_var):
    """if col(x) = X then some y (y != 0, y != x) has col(y)=Y, col(x-y)=Z."""
    valid = np.ones(G.n, dtype=bool)
    valid[0] = False
    valid[x] = False
    ys = np.nonzero(valid)[0]
    zs = G.subt[x, ys]
    pairs = {}
    for y, z in zip(ys.tolist(), zs.tolist()):
        key = (int(G.orb[y]), int(G.orb[z]))
        if key not in pairs:
            pairs[key] = (y, z)
    cl = []
    ws = []
    for (_py, _pz), (y, z) in pairs.items():
        w = next_var
        next_var += 1
        a = v(int(G.orb[y]), Y)
        b = v(int(G.orb[z]), Z)
        cl.append([-w, a])
        cl.append([-w, b])
        cl.append([-a, -b, w])
        ws.append(w)
    cl.append([-v(int(G.orb[x]), X)] + ws)
    return cl, next_var, len(pairs)


def violated_needs(G, col):
    """all (x, X, Y, Z), x != 0, whose witness family col does not satisfy."""
    n = G.n
    valid = ~np.eye(n, dtype=bool)
    valid[:, 0] = False                     # y != 0, and the diagonal y = x
    ok = {}
    for Y in (RED, B1, B2):
        cY = (col == Y)[None, :]
        for Z in (RED, B1, B2):
            m = cY & (col[G.subt] == Z) & valid
            ok[(Y, Z)] = m.any(axis=1)
    out = []
    for x in range(1, n):
        X = int(col[x])
        for (Y, Z) in NEEDS[X]:
            if not ok[(Y, Z)][x]:
                out.append((x, X, Y, Z))
    return out


def clauses_true(G, clauses, col):
    bad = 0
    for cl in clauses:
        val = False
        for l in cl:
            p = (abs(l) - 1) // 3
            c = (abs(l) - 1) % 3
            e = G.orbs[p][0]
            val = val or ((int(col[e]) == c) == (l > 0))
        bad += (not val)
    return bad


# ---------------------------------------------------------------- verifying
def phase1_verdicts(mats, tag="t3"):
    """phase-1 checker as an external black box (check_matrix only)."""
    os.makedirs(WORK, exist_ok=True)
    fp_in = os.path.join(WORK, "oracle_in_%s.json" % tag)
    fp_out = os.path.join(WORK, "oracle_out_%s.json" % tag)
    with open(fp_in, "w") as fh:
        json.dump(mats, fh)
    subprocess.run([sys.executable, "-c", ORACLE_SRC, CHECK1, fp_in, fp_out],
                   check=True)
    with open(fp_out) as fh:
        return json.load(fh)


def verify_matrix(mat, tag="t3"):
    """(ok, text) from check2 and from the external phase-1 oracle."""
    ok2, f2 = check2.check_matrix(mat)
    ok1, f1 = phase1_verdicts([mat], tag)[0]
    txt = "check2=%s phase1=%s" % ("ACCEPT" if ok2 else "REJECT",
                                   "ACCEPT" if ok1 else "REJECT")
    if not (ok2 and ok1):
        txt += " fails2=%s fails1=%s" % (str(f2[:2]), str(f1[:2]))
    return ok2 and ok1, txt


# ------------------------------------------------------------------- solver
def solve_group(moduli, timeout, solver="cadical195", verbose=False,
                phase="t3", note_extra=""):
    t0 = time.time()
    G = Group(moduli)
    row = {"group": G.name(), "order": G.n,
           "kind": "cyclic" if G.is_cyclic() else "noncyclic",
           "phase": phase, "status": "", "seconds": 0.0, "solver": solver,
           "clauses": 0, "vars": 0, "aux": 0, "iterations": 0,
           "model_check": "", "note": note_extra}
    next_var = 3 * G.P + 1
    nclause = 0
    found = None
    try:
        from pysat.solvers import Solver
        s = Solver(name=solver, bootstrap_with=[])
        for c in base_clauses(G):
            s.add_clause(c)
            nclause += 1
        deadline = t0 + timeout
        it = 0
        while True:
            it += 1
            row["iterations"] = it
            if time.time() > deadline:
                row["status"] = "TIMEOUT"
                break
            sat = s.solve()             # no interrupt: driver kills us
            if not sat:
                row["status"] = "UNSAT"
                break
            col = colouring_from_model(G, s.get_model())
            viol = violated_needs(G, col)
            if not viol:
                mat = matrix_of(G, col)
                ok, txt = verify_matrix(mat, "one_%d" % os.getpid())
                row["model_check"] = txt
                if ok:
                    R, B, C = partition_of(G, col)
                    found = {"group": G.name(), "moduli": list(G.moduli),
                             "order": G.n, "R": [list(e) for e in R],
                             "B": [list(e) for e in B],
                             "C": [list(e) for e in C],
                             "matrix": mat,
                             "verify": txt,
                             "solver": solver,
                             "seconds": round(time.time() - t0, 1)}
                    row["status"] = "SAT"
                    row["note"] += " model=found_%s.json" % G.name()
                else:
                    row["status"] = "BUG"
                    row["note"] += " both-checker verification failed"
                break
            for (x, X, Y, Z) in viol:
                cl, next_var, naux = need_clauses(G, x, X, Y, Z, next_var)
                row["aux"] += naux
                for c in cl:
                    s.add_clause(c)
                    nclause += 1
            if verbose:
                print("  it %d: %d violations, %d clauses, %.1fs"
                      % (it, len(viol), nclause, time.time() - t0), flush=True)
        row["clauses"] = nclause
        row["vars"] = next_var - 1
        s.delete()
    except Exception as exc:
        row["status"] = "ERROR"
        row["note"] += " %r" % (exc,)
    row["seconds"] = round(time.time() - t0, 1)
    return row, found


def write_found(found):
    os.makedirs(WORK, exist_ok=True)
    fn = os.path.join(HERE, "found_%s.json" % found["group"].replace("/", ""))
    tmp = fn + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(found, fh)
    os.replace(tmp, fn)
    return fn


# -------------------------------------------------------------- plan / ctor
OPEN_GROUPS = [(4, 2, 2, 2, 2), (2, 2, 2, 2, 2, 2),
               (9, 2, 2, 2), (3, 3, 2, 2, 2)]


def plan_finish(cyclic_from=73, cyclic_to=150):
    """open groups of order 64/72 first, then cyclic Z/n, n = 73..150."""
    return list(OPEN_GROUPS) + [(n,) for n in range(cyclic_from, cyclic_to + 1)]


def parse_group(txt):
    txt = txt.strip().strip("[]()")
    parts = txt.replace(",", "x").split("x")
    return tuple(int(p) for p in parts if p.strip())


# --------------------------------------------------------------------- CSV
def append_row(row):
    new = not os.path.exists(CSV)
    with open(CSV, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in FIELDS})


def read_rows():
    if not os.path.exists(CSV):
        return []
    with open(CSV, newline="") as f:
        return list(csv.DictReader(f))


def settled():
    return {r["group"] for r in read_rows() if r["status"] in ("SAT", "UNSAT")}


# ------------------------------------------------------------------ driver
def drive(plan, timeout, budget, workers, phase="t3"):
    done = settled()
    t0 = time.time()
    pending = []
    for md in plan:
        name = "x".join(str(m) for m in md)
        if name in done:
            continue
        pending.append(md)
    print("pending %d cases (%d already settled in %s)"
          % (len(pending), len(plan) - len(pending), os.path.basename(CSV)),
          flush=True)
    os.makedirs(WORK, exist_ok=True)
    running = {}                    # popen -> (md, start, logfh, jsonpath)
    idx = 0
    notrun = []
    while idx < len(pending) or running:
        now = time.time()
        over = now - t0 > budget
        if over:
            for p, (md, st, fh, jp) in list(running.items()):
                p.kill()
                fh.close()
                name = "x".join(str(m) for m in md)
                row = {"group": name, "order": int(np.prod(md)),
                       "kind": "cyclic" if len(md) == 1 else "noncyclic",
                       "phase": phase, "status": "BUDGET_KILL",
                       "seconds": round(time.time() - st, 1),
                       "solver": "cadical195",
                       "note": "killed at global budget"}
                append_row(row)
                print("[budget] killed %s" % name, flush=True)
                del running[p]
            notrun = pending[idx:]
            break
        while idx < len(pending) and len(running) < workers and not over:
            md = pending[idx]
            idx += 1
            name = "x".join(str(m) for m in md)
            logp = os.path.join(WORK, "log_%s.txt" % name)
            jp = os.path.join(WORK, "row_%s.json" % name)
            fh = open(logp, "w")
            cmd = [sys.executable, "groups2.py", "--one", name,
                   "--timeout", str(timeout), "--phase", phase,
                   "--row-json", jp]
            p = subprocess.Popen(cmd, cwd=HERE, stdout=fh,
                                 stderr=subprocess.STDOUT)
            running[p] = (md, time.time(), fh, jp)
            print("[start] %s  (%.0fs elapsed)" % (name, now - t0), flush=True)
        time.sleep(1.0)
        for p, (md, st, fh, jp) in list(running.items()):
            rc = p.poll()
            if rc is None and time.time() - st > timeout + 120:
                p.kill()
                rc = -9
            if rc is None:
                continue
            fh.close()
            name = "x".join(str(m) for m in md)
            row = None
            if os.path.exists(jp):
                try:
                    with open(jp) as gh:
                        row = json.load(gh)
                except Exception:
                    row = None
            if row is None:
                row = {"group": name, "order": int(np.prod(md)),
                       "kind": "cyclic" if len(md) == 1 else "noncyclic",
                       "phase": phase, "status": "TIMEOUT",
                       "seconds": round(time.time() - st, 1),
                       "solver": "cadical195",
                       "note": "killed by driver (rc=%s), no row json" % rc}
            append_row(row)
            print("[%s] %s %ss  (%.0fs elapsed)"
                  % (row["status"], name, row["seconds"], time.time() - t0),
                  flush=True)
            del running[p]
    for md in notrun:
        name = "x".join(str(m) for m in md)
        append_row({"group": name, "order": int(np.prod(md)),
                    "kind": "cyclic" if len(md) == 1 else "noncyclic",
                    "phase": phase, "status": "NOTRUN", "seconds": "",
                    "solver": "cadical195",
                    "note": "global budget exhausted before launch"})
    print("driver finished: %d launched, %d not run, %.0fs"
          % (idx, len(notrun), time.time() - t0), flush=True)


# ------------------------------------------------------- published 1024 rep
def rep_1024():
    """Cayley colouring of (Z/2)^10 from phase 1's repo data (data only)."""
    path = os.path.join(PHASE1, "repo", "32_65-VICTORY.txt")
    with open(path) as fh:
        light = [int(t) for t in fh.read().split()]
    assert len(light) == 88, len(light)
    B = set(light)
    R = {x ^ y for x in B for y in B} - {0}
    C = set(range(1, 1024)) - R - B
    assert len(R) + len(B) + len(C) == 1023
    col = np.zeros(1024, dtype=np.int8)
    for x in range(1, 1024):
        col[x] = RED if x in R else B1 if x in B else B2
    return col


def _test_1024():
    """the only known positive instance: both checkers, families, WLOG."""
    col = rep_1024()
    idx = np.arange(1024)
    xor = idx[:, None] ^ idx[None, :]
    mat = col[xor].tolist()
    for i in range(1024):
        mat[i][i] = -1
    print("  matrix built; running check2 (slow on 1024 points)...", flush=True)
    ok2, f2 = check2.check_matrix(mat)
    print("  check2: %s %s" % (ok2, f2[:2]), flush=True)
    ok1, f1 = phase1_verdicts([mat], "rep1024")[0]
    print("  phase1 check_matrix: %s %s" % (ok1, f1[:2]), flush=True)
    bad = 0
    if not (ok2 and ok1):
        bad += 1
    # families: no-all-non-red triangle, exhaustively (exact family)
    tri_bad = 0
    nonred = col != RED
    for x in range(1, 1024):
        if not nonred[x]:
            continue
        z = x ^ idx
        yv = idx
        m = nonred[yv] & nonred[z] & (yv != 0) & (yv != x) & (z != 0)
        tri_bad += int(m.any())
    # needs family, vectorised, from violated_needs on a 1024 Group-free table
    # (subt of (Z/2)^10 is XOR; orbits are singletons)
    viol = 0
    valid = ~np.eye(1024, dtype=bool)
    valid[:, 0] = False
    oksets = {}
    for Y in (RED, B1, B2):
        cY = (col == Y)[None, :]
        for Z in (RED, B1, B2):
            oksets[(Y, Z)] = (cY & (col[xor] == Z) & valid).any(axis=1)
    for x in range(1, 1024):
        for (Y, Z) in NEEDS[int(col[x])]:
            if not oksets[(Y, Z)][x]:
                viol += 1
    # WLOG: b <-> c swap must make the first generator red or light blue
    g = 512                                  # element (1,0,...,0)
    colsw = col.copy()
    if int(col[g]) == B2:
        colsw[col == B1] = B2
        colsw[col == B2] = B1
    wlog_ok = int(colsw[g]) in (RED, B1)
    matsw = colsw[xor].tolist()
    for i in range(1024):
        matsw[i][i] = -1
    ok2s, _ = check2.check_matrix(matsw)
    ok1s, _ = phase1_verdicts([matsw], "rep1024sw")[0]
    print("  families on the rep: tri_bad=%d needs_viol=%d ; col(g)=%d "
          "swap wlog_ok=%s check2=%s phase1=%s"
          % (tri_bad, viol, int(col[g]), wlog_ok, ok2s, ok1s), flush=True)
    if tri_bad or viol or not wlog_ok or not (ok2s and ok1s):
        bad += 1
    # one perturbation: move an element to another colour, all three reject.
    colp = col.copy()
    x0 = 191
    colp[x0] = (int(colp[x0]) + 1) % 3
    if int(colp[x0]) == RED:
        colp[x0] = B1
    matp = colp[xor].tolist()
    for i in range(1024):
        matp[i][i] = -1
    ok2p, _ = check2.check_matrix(matp)
    ok1p, _ = phase1_verdicts([matp], "rep1024p")[0]
    # families on the perturbed colouring: triangle or needs must fail
    pviol = 0
    pnonred = colp != RED
    ptri = 0
    for x in range(1, 1024):
        if not pnonred[x]:
            continue
        z = x ^ idx
        yv = idx
        m = pnonred[yv] & pnonred[z] & (yv != 0) & (yv != x) & (z != 0)
        ptri += int(m.any())
    poks = {}
    for Y in (RED, B1, B2):
        cY = (colp == Y)[None, :]
        for Z in (RED, B1, B2):
            poks[(Y, Z)] = (cY & (colp[xor] == Z) & valid).any(axis=1)
    for x in range(1, 1024):
        for (Y, Z) in NEEDS[int(colp[x])]:
            if not poks[(Y, Z)][x]:
                pviol += 1
    print("  perturbed (element %d): families tri_bad=%d needs_viol=%d ; "
          "check2=%s phase1=%s"
          % (x0, ptri, pviol, ok2p, ok1p), flush=True)
    if ok2p or ok1p or not (ptri or pviol):
        bad += 1
    return bad


def _lit_value(G, col, l):
    p = (abs(l) - 1) // 3
    c = (abs(l) - 1) % 3
    return ((int(col[G.orbs[p][0]]) == c) == (l > 0))


def _test_need_clauses():
    """Tseitin form: head clause true <=> family satisfied."""
    rng = np.random.RandomState(99)
    bad = 0
    checked = 0
    for md in [(3,), (2, 2), (2, 2, 2), (12,), (2, 6)]:
        G = Group(md)
        for _ in range(12):
            col = rng.randint(0, 3, size=G.n).astype(np.int8)
            col[0] = 0
            for members in G.orbs:
                for m in members:
                    col[m] = col[members[0]]
            for x in G.reps:
                X = int(col[x])
                for (Y, Z) in NEEDS[X]:
                    cl, _nv, _na = need_clauses(G, x, X, Y, Z, 10 ** 6)
                    # aux value from the defining triple [-a, -b, w]
                    val = {}
                    for c in cl[:-1]:                 # head excluded
                        if len(c) == 3:            # [-a, -b, w]: w = a and b
                            na, nb, w = c
                            val[w] = (_lit_value(G, col, -na)
                                      and _lit_value(G, col, -nb))
                    head = cl[-1]
                    truth = False
                    for l in head:
                        if l > 0:
                            truth = truth or val[l]        # aux witness var
                        else:
                            truth = truth or _lit_value(G, col, l)
                    # independent witness test
                    ok = False
                    for y in range(1, G.n):
                        if y != x and int(col[y]) == Y \
                                and int(col[int(G.subt[x, y])]) == Z:
                            ok = True
                            break
                    checked += 1
                    if truth != ok:
                        bad += 1
                        if bad <= 3:
                            print("  need-clause mismatch: %s x=%d (%d,%d,%d) "
                                  "head=%s ok=%s" % (G.name(), x, X, Y, Z,
                                                     truth, ok))
    print("  need-clause Tseitin test: %d families, %d mismatches"
          % (checked, bad))
    return bad


# ----------------------------------------------------------------- selftest
def selftest():
    """CNF families vs check2 vs the external phase-1 checker, small groups.

    Every orbit colouring of the small groups is enumerated:
      * check2 accepts a Cayley matrix  <=>  base(no WLOG) + all needs hold;
      * if it accepts, the b/c swap (when the first generator is c) still
        passes base(WLOG) and both checkers;
      * the matrices are cross-checked with the external phase-1 checker.
    """
    import itertools as it
    small = [(3,), (4,), (5,), (6,), (2, 2), (2, 4), (3, 3), (8,), (9,),
             (10,), (2, 2, 2), (12,), (2, 6)]
    total_mism = 0
    allmats = []
    print("group      order  P    3^P    check2ok  famok  mismatch")
    for md in small:
        G = Group(md)
        base0 = list(base_clauses(G, wlog=False))
        base1 = list(base_clauses(G, wlog=True))
        g = G.first_generator()
        nb = nf = mism = 0
        mats = []
        for assign in it.product((RED, B1, B2), repeat=G.P):
            col = np.zeros(G.n, dtype=np.int8)
            for p, members in enumerate(G.orbs):
                for m in members:
                    col[m] = assign[p]
            mat = matrix_of(G, col)
            ok, _f = check2.check_matrix(mat)
            fam = (clauses_true(G, base0, col) == 0
                   and not violated_needs(G, col))
            if bool(ok) != fam:
                mism += 1
                if mism <= 3:
                    print("  MISMATCH %s check2=%s fam=%s" % (G.name(), ok, fam))
            if ok:
                nb += 1
                mats.append(mat)
                allmats.append(mat)
                if int(col[g]) == B2:        # b/c swap keeps validity
                    cs = col.copy()
                    for i in range(G.n):
                        if cs[i] == B1:
                            cs[i] = B2
                        elif cs[i] == B2:
                            cs[i] = B1
                    mats2 = matrix_of(G, cs)
                    ok2b, _ = check2.check_matrix(mats2)
                    okw = clauses_true(G, base1, cs) == 0
                    if not (ok2b and okw):
                        mism += 1
                        print("  WLOG FAIL %s" % G.name())
            nf += bool(fam)
        print("  %-10s %5d %3d %6d %8d %6d %8d"
              % (G.name(), G.n, G.P, 3 ** G.P, nb, nf, mism))
        total_mism += mism
        if mats and len(mats) <= 400:
            v1 = phase1_verdicts(mats, "selftest")
            bad1 = sum(1 for ok1, _ in v1 if not ok1)
            if bad1:
                print("  PHASE1 DISAGREES on %d of %d accepted %s"
                      % (bad1, len(v1), G.name()))
                total_mism += bad1
    # random colourings as well: both checkers must agree (reject or accept)
    rng = np.random.RandomState(20261211)
    for md in [(2, 2, 2), (3, 3), (2, 2, 2, 2), (5,), (12,), (2, 6)]:
        G = Group(md)
        mats = []
        for _ in range(20):
            col = rng.randint(0, 3, size=G.n).astype(np.int8)
            col[0] = 0
            for p, members in enumerate(G.orbs):      # symmetrise
                c = int(col[members[0]])
                for m in members:
                    col[m] = c
            mats.append(matrix_of(G, col))
        v1 = phase1_verdicts(mats, "rand")
        bad = 0
        for mat, (ok1, f1) in zip(mats, v1):
            ok2, _f = check2.check_matrix(mat)
            if ok1 != ok2:
                bad += 1
        print("  random %-10s both checkers agree on %d/%d"
              % (G.name(), len(mats) - bad, len(mats)))
        total_mism += bad
    total_mism += _test_need_clauses()
    print("published 1024-point representation:")
    total_mism += _test_1024()
    print("selftest mismatches: %d" % total_mism)
    return 0 if total_mism == 0 else 1


# --------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--one", default=None)
    ap.add_argument("--timeout", type=float, default=900)
    ap.add_argument("--solver", default="cadical195")
    ap.add_argument("--phase", default="t3")
    ap.add_argument("--row-json", default=None)
    ap.add_argument("--append-csv", action="store_true")
    ap.add_argument("--drive", action="store_true")
    ap.add_argument("--budget", type=float, default=10800)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--cyclic-from", type=int, default=73)
    ap.add_argument("--cyclic-to", type=int, default=150)
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.drive:
        plan = plan_finish(a.cyclic_from, a.cyclic_to)
        drive(plan, a.timeout, a.budget, a.workers, a.phase)
        return 0
    if a.one:
        row, found = solve_group(parse_group(a.one), a.timeout, a.solver,
                                 a.verbose, a.phase)
        if found is not None:
            print("  model saved to %s" % write_found(found), flush=True)
        if a.row_json:
            with open(a.row_json + ".tmp", "w") as fh:
                json.dump(row, fh)
            os.replace(a.row_json + ".tmp", a.row_json)
        if a.append_csv:
            append_row(row)
        print(json.dumps(row), flush=True)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
