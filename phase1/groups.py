"""T3 -- group (Cayley) search for representations of relation algebra 32_65.

A group representation over an abelian group G is a partition of G\\{0} into
symmetric sets R, B, C (x in S iff -x in S); the Cayley colouring
col(x) = the class of x then has to satisfy, for every edge of colour X and
every mandatory cycle (X,Y,Z):

  (i)  no all-blue triangle:  for x,y in G\\{0}, x != y, x+y != 0,
       not all of col(x), col(y), col(x+y) are in {b,c}
       <=> clause (R_x or R_y or R_{x+y})
  (ii) needs: for x != 0 of colour X and each (Y,Z) in NEEDS[X] there is
       y in G, y != 0, y != x, with col(y) = Y and col(x-y) = Z.
       (witness w = u+y for the edge (u, u+x); w != u <=> y != 0 and
       w != v <=> y != x.)

This is the paper's condition (Section 2, and repo/) transported to the Cayley
setting; check.check_partition is the authority and every model found here is
passed through it before it is reported.

MERGE with T1's encode.GroupEncoding: that encoding restricts the witness set
by y != -x, i.e. it drops the witness w with (u,w) = b and (w,v) = 2x.  That is
an extra restriction, so its UNSAT is sound for the restricted problem only.
This file does not drop that witness.  See the LOG for the concrete
disagreement found on small groups (probe: `--probe-enc`).

Design
------
* one variable per (orbit of x -> -x, colour), x in G\\{0}: 3 * P variables;
* base CNF: exactly-one-colour-per-orbit + the no-all-blue-triangle family
  (deduplicated by orbit triples, sound because the classes are symmetric);
* the needs family is added LAZILY (CEGAR): solve, read the colouring off the
  model, add one wide clause per violated (x, X, Y, Z) with full Tseitin aux
  variables w <-> (colour(y)=Y and colour(x-y)=Z).  So the CNF never has more
  clauses than the violations actually met, which is what makes order ~1000
  groups reachable at all (the eager encoding is ~19 M clauses at order 1024,
  T1 measured 77 s just to evaluate it).
* only one representative x per orbit needs the needs family: replacing the
  witness y by -y maps the (x,Y,Z) constraint onto the (-x,Y,Z) constraint
  (classes are symmetric), so the families for x and -x are equivalent.
* WLOG: swapping b and c is an automorphism of the constraint set (the
  forbidden cycles are all triples from {b,c}, the needs sets of b and c are
  equal), so for the orbit of the first generator g we forbid colour c:
  clause (R_g or B_g).  This is a genuine symmetry break, it halves nothing
  important but is free.

Usage (from c15/phase1/):
  python groups.py --one "2x2x2x2" --timeout 300
  python groups.py --one "[2,2,2,2]" --timeout 300 --phase t1
  python groups.py --plan > plan.txt
  python groups.py --drive --phase t1 --timeout 60 --budget 7200 --workers 4
  python groups.py --probe-enc
Every finished case appends one row to results_T3.csv (and a JSON model to
found_<group>.json on SAT), so a killed driver keeps its results; --drive
skips cases already settled (SAT/UNSAT) in the CSV.
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time

import numpy as np
from math import gcd

import check

RED, B1, B2 = 0, 1, 2
NEEDS = check.NEEDS            # {0: all 9, 1: BLUE_NEEDS, 2: BLUE_NEEDS}
ALL_NEEDS = check.ALL_NEEDS
CSV = "results_T3.csv"
FIELDS = ["group", "order", "kind", "phase", "status", "seconds", "solver",
          "clauses", "vars", "aux", "iterations", "model_check", "note"]


# --------------------------------------------------------------- group data
class Struct(object):
    def __init__(self, moduli):
        self.moduli = tuple(int(m) for m in moduli)
        self.g = check.AbelianGroup(self.moduli)
        self.n = self.g.order
        self.els = self.g.elements()
        self.index = {e: i for i, e in enumerate(self.els)}
        zero = tuple(0 for _ in self.moduli)
        self.zero = self.index[zero]
        n = self.n
        self.neg = np.array([self.index[self.g.neg(e)] for e in self.els],
                            dtype=np.int32)
        addt = np.zeros((n, n), dtype=np.int32)
        idx = self.index
        els = self.els
        g = self.g
        for i in range(n):
            xi = els[i]
            for j in range(n):
                addt[i, j] = idx[g.add(xi, els[j])]
        self.addt = addt
        self.subt = addt[:, self.neg]          # subt[x, y] = x - y
        # orbits of x -> -x on G\{0}
        self.orb = -np.ones(n, dtype=np.int32)
        orbs = []
        for i in range(n):
            if i == self.zero or self.orb[i] >= 0:
                continue
            j = int(self.neg[i])
            members = [i] if j == i else [i, j]
            p = len(orbs)
            orbs.append(sorted(members))
            for m in members:
                self.orb[m] = p
        self.orbs = orbs
        self.P = len(orbs)
        self.reps = [o[0] for o in orbs]

    def name(self):
        return "x".join(str(m) for m in self.moduli)

    def is_cyclic(self):
        # NOT len(moduli) == 1: the moduli come from the prime partition, so
        # e.g. 13x2, 5x3x2, 11x7 are the CYCLIC groups Z/26, Z/30, Z/77
        # (CRT).  Cyclic <=> the moduli are pairwise coprime.
        return all(gcd(a, b) == 1
                   for i, a in enumerate(self.moduli)
                   for b in self.moduli[i + 1:])



def v(orb, c):
    """CNF variable of (orbit, colour)."""
    return 1 + 3 * orb + c


def colouring_from_model(S, model):
    """col[e] for every element index e (col[0] unused)."""
    pos = set(l for l in model if l > 0)
    col = np.zeros(S.n, dtype=np.int8)
    for p, members in enumerate(S.orbs):
        got = -1
        for c in (0, 1, 2):
            if v(p, c) in pos:
                got = c
                break
        if got < 0:
            got = RED                     # only reachable on a broken model
        for m in members:
            col[m] = got
    return col


def partition_of(S, col):
    R = [S.els[i] for i in range(S.n) if i and col[i] == RED]
    B = [S.els[i] for i in range(S.n) if i and col[i] == B1]
    C = [S.els[i] for i in range(S.n) if i and col[i] == B2]
    return R, B, C


# ------------------------------------------------------------------- CNF
def base_clauses(S):
    """exactly-one-colour per orbit + no-all-blue-triangle (deduplicated)."""
    n = S.n
    for p in range(S.P):
        yield [v(p, 0), v(p, 1), v(p, 2)]
        yield [-v(p, 0), -v(p, 1)]
        yield [-v(p, 0), -v(p, 2)]
        yield [-v(p, 1), -v(p, 2)]
    # WLOG: b <-> c is an automorphism of the constraint set, so the orbit of
    # the first generator may be red or light blue.
    g = _first_generator(S)
    if g is not None:
        yield [v(int(S.orb[g]), 0), v(int(S.orb[g]), 1)]
    addt, orb = S.addt, S.orb
    seen = set()
    # Triangles of the Cayley graph: vertices u, u+x, u+y (x != y) have edge
    # colours x, y, x+y, so all three edges are blue only if col(x), col(y),
    # col(x+y) are.  x = y is the triangle u, u+x, u+2x (edges x, x, 2x) and is
    # NOT covered by the x < y pairs, so the loop starts at y = x.  Pairs with
    # x + y = 0 give the degenerate u, u+x, u-x, whose third edge -2x is the
    # x = y case again.
    for x in range(1, n):
        z_row = addt[x]
        for y in range(x, n):
            z = int(z_row[y])
            if z == 0:
                continue
            key = tuple(sorted((int(orb[x]), int(orb[y]), int(orb[z]))))
            if key in seen:
                continue
            seen.add(key)
            yield [v(int(orb[x]), 0), v(int(orb[y]), 0), v(int(orb[z]), 0)]


def _first_generator(S):
    """element index of a generator: 1 for cyclic, the first non-zero
    component otherwise (kept only for the WLOG clause above)."""
    if len(S.moduli) == 1:
        return 1
    e = [0] * len(S.moduli)
    e[0] = 1
    return S.index[tuple(e)]


def need_clauses(S, x, X, Y, Z, next_var):
    """Clauses enforcing: if col(x) = X then some y (y != 0, y != x) has
    col(y) = Y and col(x-y) = Z.  Returns (clauses, next_var, naux)."""
    valid = np.ones(S.n, dtype=bool)
    valid[0] = False
    valid[x] = False
    ys = np.nonzero(valid)[0]
    zs = S.subt[x, ys]
    orb, col_of = S.orb, S.orb
    seen = {}
    for y, z in zip(ys.tolist(), zs.tolist()):
        key = (int(orb[y]), int(orb[z]))
        if key not in seen:
            seen[key] = (y, z)
    cl = []
    ws = []
    for (_py, _pz), (y, z) in seen.items():
        w = next_var
        next_var += 1
        a = v(int(orb[y]), Y)
        b = v(int(orb[z]), Z)
        cl.append([-w, a])
        cl.append([-w, b])
        cl.append([-a, -b, w])
        ws.append(w)
    cl.append([-v(int(orb[x]), X)] + ws)
    return cl, next_var, len(seen)


def violated_needs(S, col):
    """All (x, X, Y, Z) with x != 0 whose needs are not witnessed by col."""
    n = S.n
    valid = ~np.eye(n, dtype=bool)
    valid[:, 0] = False                    # y != 0
    ok = {}
    for Y in (0, 1, 2):
        cY = (col == Y)[None, :]
        for Z in (0, 1, 2):
            m = cY & (col[S.subt] == Z) & valid
            ok[(Y, Z)] = m.any(axis=1)
    out = []
    for x in range(1, n):
        X = int(col[x])
        if X < 0:
            continue
        for (Y, Z) in NEEDS[X]:
            if not ok[(Y, Z)][x]:
                out.append((x, X, Y, Z))
    return out


# ------------------------------------------------------------------ solver
def solve_group(moduli, timeout, solver="cadical195", verbose=False,
                phase="t3", note_extra=""):
    """CEGAR search for one group.  Returns a result row (dict)."""
    t0 = time.time()
    S = Struct(moduli)
    row = {"group": S.name(), "order": S.n,
           "kind": "cyclic" if S.is_cyclic() else "noncyclic",
           "phase": phase, "status": "", "seconds": 0.0, "solver": solver,
           "clauses": 0, "vars": 0, "aux": 0, "iterations": 0,
           "model_check": "", "note": note_extra}
    next_var = 3 * S.P + 1
    nclause = 0
    try:
        from pysat.solvers import Solver
        s = Solver(name=solver, bootstrap_with=[])
        for c in base_clauses(S):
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
            # NOTE: pysat's interrupt() does not work in these Windows builds
            # (probe: a random 3-SAT instance kept running past the interrupt
            # for cadical195, glucose42 and mergesat3), so the only hard bound
            # on a single solve() call is the driver's process kill.  The
            # deadline here is checked between CEGAR iterations only.
            sat = s.solve()
            if not sat:
                row["status"] = "UNSAT"
                break
            model = s.get_model()
            col = colouring_from_model(S, model)
            viol = violated_needs(S, col)
            if not viol:
                R, B, C = partition_of(S, col)
                ok, fails, _ = check.check_partition(
                    check.AbelianGroup(S.moduli), R, B, C)
                row["model_check"] = "ACCEPT" if ok else "REJECT"
                if ok:
                    row["status"] = "SAT"
                    fn = "found_%s.json" % S.name().replace("/", "")
                    with open(fn, "w") as f:
                        json.dump({"moduli": list(S.moduli),
                                   "R": [list(e) for e in R],
                                   "B": [list(e) for e in B],
                                   "C": [list(e) for e in C],
                                   "check": "check.py group " + fn,
                                   "solver": solver,
                                   "seconds": round(time.time() - t0, 1)}, f)
                    row["note"] += " model=%s" % fn
                else:
                    row["status"] = "BUG"
                    row["note"] += " checker rejected model: %s" % fails[:3]
                break
            for (x, X, Y, Z) in viol:
                cl, next_var, naux = need_clauses(S, x, X, Y, Z, next_var)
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
    except Exception as exc:               # keep the run alive, record it
        row["status"] = "ERROR"
        row["note"] += " %r" % (exc,)
    row["seconds"] = round(time.time() - t0, 1)
    return row


# ------------------------------------------------------------- group lists
def factorize(N):
    f = {}
    d = 2
    while d * d <= N:
        while N % d == 0:
            f[d] = f.get(d, 0) + 1
            N //= d
        d += 1 if d == 2 else 2
    if N > 1:
        f[N] = f.get(N, 0) + 1
    return f


def partitions(n, maxpart=None):
    """integer partitions of n as non-increasing tuples."""
    if maxpart is None:
        maxpart = n
    if n == 0:
        yield ()
        return
    for k in range(min(n, maxpart), 0, -1):
        for rest in partitions(n - k, k):
            yield (k,) + rest


def abelian_groups(N):
    """All abelian groups of order N, as tuples of prime-power moduli."""
    primes = sorted(factorize(N).items())
    out = [()]
    for p, a in primes:
        out = [t + tuple(p ** k for k in part) for t in out
               for part in partitions(a)]
    return [tuple(sorted(m, reverse=True)) for m in out]


def _pp(m):
    """the prime m is a power of, or None."""
    f = factorize(m)
    return next(iter(f)) if len(f) == 1 else None


def group_plan(nmin=26, nmax=1023):
    """Every abelian group of order N, nmin <= N <= nmax, smallest N first.

    Within an order: pure 2-groups first, then 2^a*3^b, then the rest, and
    cyclic last inside its order (a cyclic group is the most rigid and is
    usually the slowest; when the budget dies mid-order the exotic ones are
    already done).  Task text asks for (a) all cyclic Z/n first and (b) the
    non-cyclic ones second; see the LOG for why the order-first plan was used
    instead -- with a 4 h budget, sorting by order is what makes the statement
    "no group of order < X" meaningful.
    """
    plan = []
    for N in range(nmin, nmax + 1):
        gs = abelian_groups(N)
        primes = set(factorize(N))

        def key(md):
            ps = set(_pp(m) for m in md)
            return (len(md) == 1,                    # cyclic last
                    0 if ps == {2} else 1 if ps <= {2, 3} else 2,
                    tuple(-m for m in md))
        gs.sort(key=key)
        for md in gs:
            plan.append(tuple(md))
    return plan


# -------------------------------------------------------------------- CSV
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
    """groups already SAT/UNSAT, per phase-independent group name."""
    return {r["group"] for r in read_rows() if r["status"] in ("SAT", "UNSAT")}


def parse_group(txt):
    txt = txt.strip().strip("[]()")
    parts = txt.replace(",", "x").split("x")
    return tuple(int(p) for p in parts if p.strip())


# ------------------------------------------------------------------- driver
def drive(plan, phase, timeout, budget, workers, nmin=26, nmax=1023,
          kinds=("cyclic", "noncyclic"), only_orders=None):
    done = settled()
    t0 = time.time()
    pending = []
    for md in plan:
        S_name = "x".join(str(m) for m in md)
        N = 1
        for m in md:
            N *= m
        if N < nmin or N > nmax:
            continue
        kind = "cyclic" if len(md) == 1 else "noncyclic"
        if kind not in kinds:
            continue
        if only_orders is not None and N not in only_orders:
            continue
        if S_name in done:
            continue
        pending.append(md)
    print("pending %d groups (of which %d already settled)"
          % (len(pending), len(plan) - len(pending)), flush=True)
    running = {}       # popen -> (md, start, logfh)
    idx = 0
    killed = 0
    os.makedirs("logs", exist_ok=True)
    while idx < len(pending) or running:
        now = time.time()
        if now - t0 > budget:
            for p, (md, st, fh) in list(running.items()):
                p.kill()
                fh.close()
                killed += 1
            print("budget exhausted, killed %d running groups" % killed,
                  flush=True)
            break
        while idx < len(pending) and len(running) < workers:
            md = pending[idx]
            idx += 1
            name = "x".join(str(m) for m in md)
            logp = "logs/t3_%s.log" % name
            fh = open(logp, "w")
            cmd = [sys.executable, "groups.py", "--one", name,
                   "--timeout", str(timeout), "--phase", phase]
            p = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT)
            running[p] = (md, time.time(), fh)
            print("[start] %s  (%.0fs elapsed)" % (name, now - t0), flush=True)
        time.sleep(1.0)
        for p, (md, st, fh) in list(running.items()):
            rc = p.poll()
            hard = timeout + 30
            if rc is None and time.time() - st > hard:
                p.kill()
                fh.close()
                rc = -9
            if rc is not None:
                if rc != 0:
                    fh.close()
                    name = "x".join(str(m) for m in md)
                    row = {"group": name, "order": int(np.prod(md)),
                           "kind": "cyclic" if len(md) == 1 else "noncyclic",
                           "phase": phase, "status": "TIMEOUT",
                           "seconds": round(time.time() - st, 1),
                           "solver": "cadical195", "model_check": "",
                           "note": "killed by driver (rc=%s)" % rc}
                    append_row(row)
                    print("[kill] %s rc=%s" % (name, rc), flush=True)
                else:
                    fh.close()
                    print("[done] %s  (%.0fs elapsed)"
                          % ("x".join(str(m) for m in md), time.time() - t0),
                          flush=True)
                del running[p]
    print("driver finished: %d launched, %.0fs"
          % (idx, time.time() - t0), flush=True)


# -------------------------------------------------------- encoding probe
def _witness_sets(S, x):
    """(mine, theirs) as dicts (Y,Z) -> set of orbit pairs.

    mine:   w = u + y,  colour(y)=Y, colour(x-y)=Z,  y != 0, y != x.
    theirs: encode.GroupEncoding's family for x: w = u - y,
            colour(y)=Y, colour(x+y)=Z, y != 0, y != x, x+y != 0.
    Both are the same set of points w != u, v; the difference is that theirs
    also drops the witness y = -x in my coordinates, i.e. the point w = u - x
    with edge colours (col(x), col(2x)).
    """
    n = S.n
    mine = {k: set() for k in ALL_NEEDS}
    theirs = {k: set() for k in ALL_NEEDS}
    for y in range(1, n):
        if y == x:
            continue
        py = int(S.orb[y])
        z = int(S.subt[x, y])              # x - y
        if z != 0:
            mine[(0, 0)].add((py, int(S.orb[z])))
        z2 = int(S.addt[x, y])             # x + y
        if z2 != 0:
            theirs[(0, 0)].add((py, int(S.orb[z2])))
    # fills: pair sets do not depend on (Y,Z), only the witness points do;
    # for the comparison at colouring level we need, for each (Y,Z), the
    # candidate pairs, which is the same list in both codes.
    return mine[(0, 0)], theirs[(0, 0)]


def probe_enc():
    """Is this file's needs condition the same as encode.GroupEncoding's?

    encode.GroupEncoding iterates witness y with y != 0, x+y != 0, y != x and
    reads colours (col(y), col(x+y)) -- i.e. it uses the point w = u - y.  In
    the coordinates used here (w = u + y', colours (col(y'), col(x-y'))) that
    excludes y' = x (correct: w = v) *and* y' = -x (wrong: w = u - x, the point
    whose edges are x and 2x).  So this file's needs family is strictly
    stronger whenever 2x != 0; for exponent-2 groups y' = -x is y' = x and the
    two encodings coincide, which is why the T1 check of the (Z/2)^10
    representation (and the random cross-check on 7 small groups) could not
    see it.
    """
    print("group       order  orbits  orbits whose needs family has a witness "
          "that encode.py drops (y=-x: point u-x, edges x and 2x)")
    for md in ([3], [5], [7], [4], [8], [9], [2, 2], [2, 6], [3, 3], [10],
               [12], [2, 2, 2], [5, 5], [11], [2, 2, 2, 2]):
        S = Struct(md)
        extra = 0
        example = ""
        for x in S.reps:
            mine, theirs = _witness_sets(S, x)
            d = mine - theirs
            if d:
                extra += 1
                if not example:
                    pz = int(S.orb[int(S.addt[x, x])]) if int(S.addt[x, x]) else -1
                    example = (" x=%d: 2x=%d, dropped pair (orb(-x),orb(2x))="
                               "(%d,%d)" % (x, int(S.addt[x, x]),
                                            int(S.orb[int(S.neg[x])]), pz))
        print("  %-12s %5d %6d  %d / %d%s"
              % (S.name(), S.n, S.P, extra, S.P, example))


# ---------------------------------------------------------------- selftest
def _base_ok(S, col):
    for cl in base_clauses(S):
        vals = []
        for l in cl:
            p = (abs(l) - 1) // 3
            c = (abs(l) - 1) % 3
            e = S.orbs[p][0]
            vals.append((col[e] == c) == (l > 0))
        if not any(vals):
            return False
    return True


def _colouring_from_assign(S, assign):
    col = np.zeros(S.n, dtype=np.int8)
    for p, mem in enumerate(S.orbs):
        for m in mem:
            col[m] = assign[p]
    return col


def selftest():
    """(1) brute force vs this file's CNF families on small groups,
    (2) random colourings on medium groups, (3) the published 1024 rep."""
    print("== brute force, small groups: #solutions (check.py authority) vs "
          "families-satisfied")
    for md in [(3,), (4,), (2, 2), (5,), (6,), (7,), (8,), (2, 4), (3, 3),
               (9,), (2, 2, 2), (10,), (12,), (2, 6)]:
        S = Struct(md)
        grp = check.AbelianGroup(list(md))
        nb = nf = mism = 0
        for assign in _all_orbit_colourings(S):
            col = _colouring_from_assign(S, assign)
            R, B, C = partition_of(S, col)
            ok, _f, _p = check.check_partition(grp, R, B, C)
            mine = _base_ok(S, col) and not violated_needs(S, col)
            nb += bool(ok)
            nf += bool(mine)
            mism += (bool(ok) != mine)
        print("  %-8s order %4d  3^P=%5d  check=%d  families=%d  mismatch=%d"
              % (S.name(), S.n, 3 ** S.P, nb, nf, mism))

    print("== random symmetric partitions, medium groups")
    rng = np.random.RandomState(7)
    for md in [(2, 2, 2, 2), (3, 3, 3), (2, 4, 8), (5, 5, 5), (2, 2, 2, 2, 2, 2),
               (7, 7), (2, 3, 5), (11, 11)]:
        S = Struct(md)
        grp = check.AbelianGroup(list(md))
        bad = 0
        for _ in range(20):
            col = rng.randint(0, 3, size=S.P).astype(np.int8)
            full = _colouring_from_assign(
                S, [col[p] for p in range(S.P)])
            R, B, C = partition_of(S, full)
            ok, _f, _p = check.check_partition(grp, R, B, C)
            mine = _base_ok(S, full) and not violated_needs(S, full)
            bad += (bool(ok) != mine)
        print("  %-14s order %4d  0/20 mismatches: %s"
              % (S.name(), S.n, bad == 0))

    print("== published (Z/2)^10 representation through this file's families")
    grp, R, B, C = check.rep_1024()
    md = [2] * 10
    S = Struct(md)
    assign = [0] * S.P
    colset = {}
    for Scl, cc in ((R, RED), (B, B1), (C, B2)):
        for e in Scl:
            colset[S.index[e]] = cc
    col = np.array([0] + [colset[i] for i in range(1, S.n)], dtype=np.int8)
    nb = sum(1 for cl in base_clauses(S)
             if any((col[S.orbs[(abs(l) - 1) // 3][0]] == (abs(l) - 1) % 3)
                    == (l > 0) for l in cl))
    total = sum(1 for _ in base_clauses(S))
    viol = violated_needs(S, col)
    ok, fails, _ = check.check_partition(grp, R, B, C)
    print("  base clauses true: %d/%d ; violated needs: %d ; check.py: %s"
          % (nb, total, len(viol), ok))
    return 0


# -------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--one", default=None)
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument("--phase", default="t3")
    ap.add_argument("--solver", default="cadical195")
    ap.add_argument("--budget", type=float, default=14400)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--nmin", type=int, default=26)
    ap.add_argument("--nmax", type=int, default=1023)
    ap.add_argument("--kinds", default="cyclic,noncyclic")
    ap.add_argument("--orders", default=None, help="comma list of orders")
    ap.add_argument("--drive", action="store_true")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--probe-enc", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.probe_enc:
        probe_enc()
        return 0
    if a.plan:
        for md in group_plan(a.nmin, a.nmax):
            print("x".join(str(m) for m in md))
        return 0
    if a.one:
        md = parse_group(a.one)
        row = solve_group(md, a.timeout, a.solver, a.verbose, a.phase)
        append_row(row)
        print(json.dumps(row), flush=True)
        return 0
    if a.drive:
        plan = group_plan(a.nmin, a.nmax)
        orders = None
        if a.orders:
            orders = set(int(x) for x in a.orders.split(","))
        drive(plan, a.phase, a.timeout, a.budget, a.workers, a.nmin, a.nmax,
              tuple(x for x in a.kinds.split(",") if x), orders)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
