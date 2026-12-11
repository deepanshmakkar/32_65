"""Independent SAT encoding of the point problem for 32_65 (phase 2, T1).

Written from scratch from the definition in `research/STEP10_C15P2.md`; it does
NOT import or reuse `c15/phase1/encode.py`.  Only the *content* of the phase-2
normal form is shared with phase 1 (`wlog` variant) and it is re-derived here
(see `check2.py` and LOG.md).

Variables, for i < j and c in {0,1,2}:
    e(i,j,c)     edge {i,j} has colour c          (0 = red, 1 = b, 2 = c)

Clauses:
  * one colour per edge: (e0 v e1 v e2), (-ec v -ec') for c < c';
  * (i) every triangle has a red edge: (e_ij0 v e_ik0 v e_jk0);
  * (ii) needs: auxiliary u(i,j,k,y,z) for every edge {i,j}, every third point
    k and every ordered pair (y,z) that some colour needs, with
        u -> (e(i,k,y) and e(k,j,z))
    (only these two directions are needed: u is existentially chosen), and for
    every edge colour x and every (y,z) needed by x
        ( -e(i,j,x) v  u(i,j,k1,y,z) v ... v u(i,j,k_{m-2},y,z) ).
  * normal form (`--normal-form`): the 39 units derived in check2/LOG.md;
  * rowlex (`--rowlex`, needs the normal form): the free points 10..m-1 are
    sorted lexicographically by their colour row to the frozen points 0..9 in
    index order, consecutive pairs compared by a prefix-all-equal chain.
    Permuting free points is a symmetry that keeps every frozen unit, so no
    solution is lost.

CLI (one case per process; the *parent* kills it at its cap, because pysat's
interrupt does not work on this machine):
    python encode2.py --m 23 --normal-form --solver cadical195 --out case.json
Options: --no-rowlex, --plain (no normal form, no rowlex), --drop r,b,b
(drop the needs family (x=r, (y,z)=(b,b)) -- T1 test 2 only), --matrix
(include the model matrix in the JSON).
"""
import argparse
import json
import os
import shutil
import sys
import time

from check2 import RED, B1, B2, NAME, pairs_needed, normal_form_units

SOLVERS = {
    "cadical195": ("pysat.solvers", "Cadical195"),
    "glucose42": ("pysat.solvers", "Glucose42"),
    "mergesat3": ("pysat.solvers", "Mergesat3"),
    "minisat22": ("pysat.solvers", "Minisat22"),
}

COLOURS = (RED, B1, B2)


class PointCNF(object):
    """CNF for a point representation on m points."""

    def __init__(self, m, normal_form=False, rowlex=None, drop_family=None,
                 drop_colour=None):
        assert m >= 3
        if rowlex is None:
            rowlex = bool(normal_form)
        if rowlex and not normal_form:
            raise ValueError("rowlex needs the normal form (frozen points)")
        self.m = m
        self.drop = drop_family
        self.nv = 0
        self.families = []                # (name, [clause])
        self.ev = {}
        k = 0
        for i in range(m):
            for j in range(i + 1, m):
                for c in COLOURS:
                    self.nv += 1
                    self.ev[(i, j, c)] = self.nv
                k += 1
        assert k * 3 == self.nv
        self.needs = {x: ([] if x == drop_colour else
                          pairs_needed(x, drop_family)) for x in COLOURS}
        self.nf_units = normal_form_units() if normal_form else []
        if normal_form:
            need_v = max(max(i, j) for (i, j, _c) in self.nf_units)
            if need_v >= m:
                raise ValueError("normal form needs m >= %d" % (need_v + 1))
        self.frozen = sorted({v for (i, j, _c) in self.nf_units for v in (i, j)})
        self._build(rowlex)
        self.nclauses = sum(len(cl) for (_n, cl) in self.families)

    # -- helpers
    def e(self, i, j, c):
        if i > j:
            i, j = j, i
        return self.ev[(i, j, c)]

    def fresh(self):
        self.nv += 1
        return self.nv

    # -- build
    def _build(self, rowlex):
        m = self.m
        add = self.families.append

        cl = []
        for i in range(m):
            for j in range(i + 1, m):
                cl.append([self.e(i, j, RED), self.e(i, j, B1), self.e(i, j, B2)])
                for a in range(3):
                    for b in range(a + 1, 3):
                        cl.append([-self.e(i, j, COLOURS[a]),
                                   -self.e(i, j, COLOURS[b])])
        add(("one-colour-per-edge", cl))

        cl = []
        for i in range(m):
            for j in range(i + 1, m):
                for k in range(j + 1, m):
                    cl.append([self.e(i, j, RED), self.e(i, k, RED),
                               self.e(j, k, RED)])
        add(("no-all-blue-triangle", cl))

        # (ii) auxiliary definitions, one var per (edge, third point, pair)
        pairs = sorted({p for x in COLOURS for p in self.needs[x]})
        aux = {}
        cl = []
        for i in range(m):
            for j in range(i + 1, m):
                for k in range(m):
                    if k == i or k == j:
                        continue
                    for (y, z) in pairs:
                        u = self.fresh()
                        aux[(i, j, k, y, z)] = u
                        cl.append([-u, self.e(i, k, y)])
                        cl.append([-u, self.e(k, j, z)])
        add(("needs-witness-definitions", cl))

        cl = []
        for i in range(m):
            for j in range(i + 1, m):
                for x in COLOURS:
                    for (y, z) in self.needs[x]:
                        c = [-self.e(i, j, x)]
                        for k in range(m):
                            if k == i or k == j:
                                continue
                            c.append(aux[(i, j, k, y, z)])
                        cl.append(c)
        add(("needs-satisfied", cl))

        if self.nf_units:
            add(("normal-form-units",
                 [[self.e(i, j, c)] for (i, j, c) in self.nf_units]))
        if rowlex:
            add(("rowlex", self._rowlex()))

    def _rowlex(self):
        """Consecutive free points u < v (index order): row(u) <=lex row(v)."""
        m = self.m
        fr = self.frozen
        free = [v for v in range(m) if v not in self.frozen]
        cl = []
        for t in range(len(free) - 1):
            u, v = free[t], free[t + 1]
            # p[t] (t >= 1) means "rows equal on positions 0..t-1"; p[0] is true.
            prev = None
            for t2 in range(len(fr) + 1):
                # lex: prefix equal up to t2-1  =>  col(u,fr[t2]) <= col(v,fr[t2])
                if t2 < len(fr):
                    f = fr[t2]
                    for a in (1, 2):
                        for b in range(a):
                            guard = [-self.e(u, f, COLOURS[a]),
                                     -self.e(v, f, COLOURS[b])]
                            if prev is not None:
                                guard = [-prev] + guard
                            cl.append(guard)
                if t2 == len(fr):
                    break
                # p[t2+1] <-> (p[t2] and equal at position fr[t2])
                f = fr[t2]
                nxt = self.fresh()
                if prev is not None:
                    cl.append([-nxt, prev])
                for c in COLOURS:
                    eq = [-self.e(u, f, c), self.e(v, f, c)]
                    cl.append([-nxt] + eq)
                    cl.append([-nxt, -self.e(v, f, c), self.e(u, f, c)])
                    back = [-self.e(u, f, c), -self.e(v, f, c), nxt]
                    if prev is not None:
                        back = [-prev] + back
                    cl.append(back)
                prev = nxt
        return cl

    # -- output
    def clause_stream(self):
        for (_n, cl) in self.families:
            for c in cl:
                yield c

    def family_stats(self):
        return [(n, len(cl)) for (n, cl) in self.families]

    def matrix_from_model(self, model):
        pos = set(l for l in model if l > 0)
        mat = [[-1] * self.m for _ in range(self.m)]
        for i in range(self.m):
            for j in range(i + 1, self.m):
                got = 0
                for c in COLOURS:
                    if self.e(i, j, c) in pos:
                        got += 1
                        mat[i][j] = mat[j][i] = c
                if got != 1:
                    raise AssertionError("edge (%d,%d) has %d colours in model"
                                         % (i, j, got))
        return mat


def parse_drop(s):
    if not s:
        return None
    p = s.split(",")
    if len(p) != 3:
        raise ValueError("--drop expects x,y,z")
    d = {"r": RED, "b": B1, "c": B2}
    return tuple(d[v] for v in p)


def write_cnf(path, enc):
    """DIMACS of the whole formula (needed by drat-trim for T2)."""
    with open(path, "w") as fh:
        fh.write("p cnf %d %d\n" % (enc.nv, enc.nclauses))
        for c in enc.clause_stream():
            fh.write(" ".join(str(l) for l in c) + " 0\n")
    return os.path.getsize(path)


def dump_proof(solver, path):
    """Copy CaDiCaL's binary DRAT trace out of its temp file, in chunks."""
    import pysat.solvers as pss
    pss.pysolvers.flushpr(solver.prfp)
    solver.prfile.seek(0)
    with open(path, "wb") as fh:
        shutil.copyfileobj(solver.prfile, fh, 1 << 20)
    return os.path.getsize(path)


def solve_one(args):
    t0 = time.time()
    enc = PointCNF(args.m, normal_form=args.normal_form,
                   rowlex=(args.rowlex and args.normal_form),
                   drop_family=parse_drop(args.drop),
                   drop_colour=(parse_drop(args.drop_colour + ",r,r")[0]
                                if args.drop_colour else None))
    t_enc = time.time() - t0
    cnf_bytes = write_cnf(args.cnf, enc) if args.cnf else 0

    mod, cls = SOLVERS[args.solver]
    m = __import__(mod, fromlist=[cls])
    solver_cls = getattr(m, cls)

    t1 = time.time()
    if args.proof:
        solver = solver_cls(with_proof=True)
        for c in enc.clause_stream():
            solver.add_clause(c)
    else:
        solver = solver_cls(bootstrap_with=list(enc.clause_stream()))
    status, mat = None, None
    proof_bytes = ""
    try:
        if solver.solve():
            status = "SAT"
            model = solver.get_model()
            if args.matrix or args.m <= 24:
                mat = enc.matrix_from_model(model)
        else:
            status = "UNSAT"
            if args.proof:
                try:
                    proof_bytes = dump_proof(solver, args.proof)
                except Exception as exc:                # noqa: BLE001
                    proof_bytes = "proof-failed:%s" % exc
    finally:
        solver.delete()
    t_solve = time.time() - t1

    out = {"m": args.m, "solver": args.solver, "status": status,
           "seconds": round(t_solve, 1), "encode_seconds": round(t_enc, 1),
           "vars": enc.nv, "clauses": enc.nclauses,
           "cnf": args.cnf or "", "cnf_bytes": cnf_bytes,
           "proof": args.proof or "", "proof_bytes": proof_bytes,
           "normal_form": bool(enc.nf_units),
           "rowlex": any(n == "rowlex" for (n, _c) in enc.families),
           "drop": (args.drop or "") + (("|colour=" + args.drop_colour)
                                        if args.drop_colour else ""),
           "nf_units": len(enc.nf_units),
           "families": enc.family_stats()}
    if mat is not None:
        out["matrix"] = mat
    with open(args.out, "w") as fh:
        json.dump(out, fh)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--m", type=int, required=True)
    ap.add_argument("--normal-form", action="store_true")
    ap.add_argument("--no-rowlex", dest="rowlex", action="store_false")
    ap.add_argument("--plain", action="store_true",
                    help="no normal form, no rowlex")
    ap.add_argument("--drop", default="",
                    help="r,b,b drops the (x=r,(b,b)) needs family")
    ap.add_argument("--drop-colour", default="",
                    help="r drops every needs family of edges of colour r")
    ap.add_argument("--solver", default="cadical195", choices=sorted(SOLVERS))
    ap.add_argument("--out", required=True)
    ap.add_argument("--cnf", default="", help="write DIMACS here (T2)")
    ap.add_argument("--proof", default="",
                    help="write binary DRAT here (cadical195 only; T2)")
    ap.add_argument("--matrix", action="store_true")
    ap.set_defaults(rowlex=True)
    args = ap.parse_args(argv)
    if args.plain:
        args.normal_form = False
    out = solve_one(args)
    print(json.dumps({k: v for k, v in out.items() if k != "matrix"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
