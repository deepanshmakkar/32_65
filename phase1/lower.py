"""T2 -- point SAT at m >= 23: can the lower bound 26 be pushed?

Runs the point encoding of `encode.py` (m points, one variable per edge colour,
no-all-blue-triangle, needs for EVERY edge) on a portfolio of solvers, with a
frozen normal form and extra symmetry breaking.  One child *process* per
(m, variant, solver), killed from the outside when its budget runs out (CaDiCaL
refuses `interrupt`, so an external kill is the only portable timeout), and one
row appended to results_T2.csv the moment each case finishes, so a stopped run
keeps its results.

Everything added to the base encoding is either
  (cons) an immediate consequence of the definition (no solution is lost), or
  (WLOG) a normal form: an argument that some solution has the property, so
         restricting the search to it loses no solvability, or
  (CHOICE) a frozen configuration copied from the paper / repository that I
         could NOT prove WLOG myself.  An UNSAT obtained with such a variant is
         a statement about that frozen search space only, not about 32_65.
The class of each family is in FAMILY_NOTES and in results_T2_families.txt.

usage (from c15/phase1/):
  python lower.py --meta                     # solver/version banner
  python lower.py --calibrate                # m = 23, 24, 25 (paper: UNSAT)
  python lower.py --main [--budget SEC]      # m = 26, 27, 28
  python lower.py --child M VARIANT SOLVER T # internal: one case
"""
import argparse
import concurrent.futures as cf
import json
import os
import shutil
import subprocess
import sys
import time

import numpy as np

import check
from encode import PointEncoding, RED, BLUE1, BLUE2, POINT_PRECOLOR_REPO

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "results_T2.csv")
FAMFILE = os.path.join(HERE, "results_T2_families.txt")
METAFILE = os.path.join(HERE, "results_T2_meta.txt")
LOGDIR = os.path.join(HERE, "logs")

CSV_HEADER = ("m,variant,solver,status,seconds,vars,clauses,model_check,"
              "proof_bytes,note\n")


# ------------------------------------------------------------------ families
# (WLOG) Figure 3 of Lemma 14, with the global b<->c exchange (an automorphism
# of 32_65: b and c have the same need sets and the same forbidden cycles)
# used to fix which mixed witness is (r,b) and which is (c,b):
#   x0x1 red; x2 = (b,b), x3 = (b,c), x4 = (c,b), x5 = (c,c) are the four
#   blue-blue needs of x0x1; x6 = (r,b), x7 = (b,r), x8 = (r,c), x9 = (c,r) are
#   its four mixed needs.  Lemma 12 says these nine witnesses are distinct, so
#   any representing graph is isomorphic (relabelling + maybe b<->c) to one
#   containing this pattern.
# (cons) the red K4 on {2,3,4,5}: x0 and x1 each have two blue edges into it,
#   so every edge inside it must be red (else an all-blue triangle);
# (cons) the 16 edges {2..5}x{6..9} red: x1 has two blue edges to each of
#   x2,x3,x4,x5 and one to x6 (resp. x0 to x7, x1 to x8, x0 to x9), so each of
#   those 16 edges is red or there is an all-blue triangle.
RED_WLOG = ([(0, 1), (0, 6), (1, 7), (0, 8), (1, 9)]
            + [(a, b) for a in (2, 3, 4, 5) for b in range(a + 1, 6)]      # K4
            + [(a, b) for a in (2, 3, 4, 5) for b in (6, 7, 8, 9)])       # cross
BLUE1_WLOG = [(0, 2), (1, 2), (0, 3), (1, 4), (1, 6), (0, 7)]
BLUE2_WLOG = [(1, 3), (0, 4), (0, 5), (1, 5), (1, 8), (0, 9)]

# (CHOICE) the repository's frozen Figure 3/5 configuration, copied from
# repo/'SAT solver 32_65.ipynb' (T1, POINT_PRECOLOR_REPO).  On top of the WLOG
# part it freezes a red K6 on {0,1,10,11,12,13} and the red edges inside
# {6,...,9}.  Corollary 20 gives *some* red K6 for m >= 18 and Corollary 24 a
# red K7 for m >= 23, but neither says such a clique can be positioned to share
# the edge x0x1 the way Figure 5 does, so I have no WLOG proof of this part.
RED_REPO = sorted(POINT_PRECOLOR_REPO[RED])
BLUE1_REPO = sorted(POINT_PRECOLOR_REPO[BLUE1])
BLUE2_REPO = sorted(POINT_PRECOLOR_REPO[BLUE2])

VARIANTS = {}
for _nm, (_r, _b1, _b2) in {
        "wlog": (RED_WLOG, BLUE1_WLOG, BLUE2_WLOG),
        "repo": (RED_REPO, BLUE1_REPO, BLUE2_REPO),
        "union": (sorted(set(RED_WLOG) | set(RED_REPO)),
                  sorted(set(BLUE1_WLOG) | set(BLUE1_REPO)),
                  sorted(set(BLUE2_WLOG) | set(BLUE2_REPO)))}.items():
    _fr = sorted({v for p in _r + _b1 + _b2 for v in p})
    VARIANTS[_nm] = (_r, _b1, _b2, _fr)

FAMILY_NOTES = [
    ("exactly-one-colour-per-edge", "def",
     "m points, exactly one of r/b/c per edge (paper Sigma0)"),
    ("no-all-blue-triangle", "def",
     "paper Sigma3: every triangle has a red edge"),
    ("needs-witness-definitions", "def",
     "Tseitin u <-> (ik has colour y and kj has colour z)"),
    ("needs-satisfied", "def",
     "Sigma2+Sigma4+Sigma5+Sigma6: every edge meets all of its needs "
     "(9 for r, the 5 cycles through r for b and c)"),
    ("frozen-units", "WLOG/CHOICE",
     "units of the frozen normal form of that variant, see the file header"),
    ("rowlex", "WLOG",
     "the non-frozen vertices are sorted lexicographically by their colour row "
     "to the frozen vertices (in index order): permuting non-frozen vertices "
     "is a symmetry that keeps every frozen literal, so one sorted "
     "representative of every solution always exists"),
]


# ------------------------------------------------------------------ builder
def build(m, variant, rowlex=True):
    """Return a PointEncoding for m points with the frozen normal form."""
    red, blue1, blue2, frozen = VARIANTS[variant]
    for (i, j) in red + blue1 + blue2:
        if max(i, j) >= m:
            raise ValueError("variant %s needs m > %d" % (variant, max(i, j)))
    seen = {}
    for c, S in ((RED, red), (BLUE1, blue1), (BLUE2, blue2)):
        for (i, j) in S:
            k = (min(i, j), max(i, j))
            if k in seen and seen[k] != c:
                raise ValueError("frozen conflict at %r" % (k,))
            seen[k] = c
    enc = PointEncoding(m, symbreak=False, precolor=False)
    enc.families.append(("frozen-units",
                         [[enc.e(i, j, c)] for c, S in
                          ((RED, red), (BLUE1, blue1), (BLUE2, blue2))
                          for (i, j) in sorted(S)]))
    if rowlex:
        enc.families.append(("rowlex", _rowlex_clauses(enc, frozen)))
    return enc


def _rowlex_clauses(enc, frozen):
    """Sort the rows of the non-frozen vertices lexicographically.

    Consecutive free vertices u, u1 get row(u) <=lex row(u1), where the row is
    the colour sequence (u,f_0), ..., (u,f_{f-1}) over the frozen vertices in
    increasing index order.  Lex <= is encoded with a prefix-all-equal chain.
    Verified against brute force on all 729 colourings of K4 (frozen {0}), all
    59049 colourings of K5 (frozen {0,1}) and 3001 of K6 -- 0 mismatches.
    """
    free = [v for v in range(enc.m) if v not in frozen]
    cl = []
    for u, u1 in zip(free, free[1:]):
        prev = None                      # None means p_0 = TRUE
        for i, fv in enumerate(frozen):
            # under p_i: colour(u) towards fv must not exceed that of u1
            for c1 in (1, 2):
                for c2 in range(c1):
                    lits = [-enc.e(u, fv, c1), -enc.e(u1, fv, c2)]
                    cl.append(lits if prev is None else [-prev] + lits)
            if i == len(frozen) - 1:
                break                    # p_i would never be used
            eq = enc.new_var()           # eq_i <-> (u and u1 agree on fv)
            both = enc.new_var()         # p_i = p_{i-1} and eq_i
            for c in (0, 1, 2):
                cl.append([-enc.e(u, fv, c), -enc.e(u1, fv, c), eq])
            for c in (0, 1, 2):
                cl.append([-eq, -enc.e(u, fv, c), enc.e(u1, fv, c)])
                cl.append([-eq, enc.e(u, fv, c), -enc.e(u1, fv, c)])
            if prev is None:
                cl.append([-eq, both])
                cl.append([eq, -both])
            else:
                cl.append([-prev, -eq, both])
                cl.append([-both, prev])
                cl.append([-both, eq])
            prev = both
    return cl


# ------------------------------------------------------------------ solvers
# Cadical195.interrupt() raises NotImplementedError, so CaDiCaL cases can only
# be stopped from outside; every case is a child process and the parent kills
# it, which works for all of them.
SOLVERS = {
    "cadical195": "Cadical195",
    "cadical195-proof": "Cadical195",
    "glucose42": "Glucose42",
    "mergesat3": "Mergesat3",
    "maplechrono": "MapleChrono",
}


def solver_banner():
    import pysat
    import pysat.solvers as pss
    out = ["python %s, numpy %s, python-sat %s"
           % (sys.version.split()[0], np.__version__, pysat.__version__)]
    for key in SOLVERS:
        cls = getattr(pss, SOLVERS[key])
        doc = (cls.__doc__ or "").strip().splitlines()[0]
        out.append("%-18s %-12s %s%s"
                   % (key, SOLVERS[key], doc,
                      " (binary DRAT tracing)" if key.endswith("-proof") else ""))
    return "\n".join(out)


# ---------------------------------------------------------------- one case
def run_case(m, variant, solverkey, timeout):
    """Solve one (m, variant, solver) case; return a dict of the result."""
    import threading
    import pysat.solvers as pss
    cls = getattr(pss, SOLVERS[solverkey])
    want_proof = solverkey.endswith("-proof")
    t0 = time.time()
    enc = build(m, variant)
    cnf = enc.to_cnf()
    try:
        solver = cls(with_proof=want_proof)
    except TypeError:                # Mergesat3 has no with_proof argument
        solver = cls()
    for c in cnf.clauses:
        solver.add_clause(c)
    out = dict(m=m, variant=variant, solver=solverkey, vars=enc.nvars,
               clauses=len(cnf.clauses), proof_bytes="")
    timer = None
    if solverkey not in ("cadical195", "cadical195-proof"):
        # these do support an internal interrupt; belt and braces for the
        # case where the parent's kill does not land
        timer = threading.Timer(timeout, solver.interrupt)
        timer.daemon = True
        timer.start()
    try:
        res = solver.solve_limited(expect_interrupt=True)
    except NotImplementedError:
        res = solver.solve()
    finally:
        if timer is not None:
            timer.cancel()
    out["seconds"] = round(time.time() - t0, 1)
    if res is None:
        out["status"] = "TIMEOUT"
    elif res:
        mat = enc.matrix_from_model(solver.get_model())
        ok, fails = check.check_matrix(mat)
        out["status"] = "SAT" if ok else "SAT-REJECTED"
        out["model_check"] = "%s" % ok
        out["note"] = "" if ok else "; ".join(fails[:2])
        if ok:
            path = os.path.join(HERE, "found_point_m%d_%s.json" % (m, variant))
            with open(path, "w") as fh:
                json.dump({"m": m, "variant": variant, "solver": solverkey,
                           "matrix": mat}, fh)
            out["model_path"] = path
    else:
        out["status"] = "UNSAT"
        out["model_check"] = ""
        if want_proof:
            out["proof_bytes"] = dump_proof(solver, m, variant)
            out["note"] = "binary DRAT traced by CaDiCaL"
    try:
        solver.delete()
    except Exception:                                  # noqa: BLE001
        pass
    return out


def dump_proof(solver, m, variant):
    """Copy CaDiCaL's binary DRAT proof out of its temp file, chunk by chunk."""
    path = os.path.join(HERE, "lower_%d_%s_cadical.drat.bin" % (m, variant))
    try:
        import pysat.solvers as pss
        pss.pysolvers.flushpr(solver.prfp)
        solver.prfile.seek(0)
        with open(path, "wb") as fh:
            shutil.copyfileobj(solver.prfile, fh, 1 << 20)
        return str(os.path.getsize(path))
    except Exception as exc:                          # noqa: BLE001
        return "proof-failed:%s" % exc


def child_main(argv):
    m, variant, solverkey, timeout = argv[0], argv[1], argv[2], float(argv[3])
    res = run_case(int(m), variant, solverkey, timeout)
    print("JSON " + json.dumps(res), flush=True)
    return 0


# ---------------------------------------------------------------- driver
def _safe(x):
    return str(x).replace(",", ";").replace("\n", " ")


def _row(res):
    return ("%d,%s,%s,%s,%.1f,%s,%s,%s,%s,%s\n"
            % (res["m"], _safe(res["variant"]), _safe(res["solver"]),
               _safe(res["status"]), res["seconds"], res["vars"],
               res["clauses"], _safe(res.get("model_check", "")),
               _safe(res.get("proof_bytes", "")), _safe(res.get("note", ""))))


def _append(text):
    with open(CSV, "a", newline="", encoding="utf-8") as fh:
        fh.write(text)
        fh.flush()


def _size(m, variant):
    enc = build(m, variant)
    return enc.nvars, enc.nclauses()


def run_m(m, variants, solvers, timeout):
    tasks = [(m, v, s) for v in variants for s in solvers]
    sizes = {(v): _size(m, v) for v in variants}
    print("[m=%d] %d cases, %d s cap each: %s"
          % (m, len(tasks), timeout,
             ", ".join("%s/%s" % (v, s) for v in variants for s in solvers)),
          flush=True)
    t0 = time.time()

    def one(task):
        mm, v, s = task
        t1 = time.time()
        try:
            p = subprocess.run([sys.executable, os.path.abspath(__file__),
                                "--child", str(mm), v, s, str(timeout)],
                               capture_output=True, text=True,
                               timeout=timeout + 30)
            lines = [l for l in p.stdout.splitlines() if l.startswith("JSON ")]
            if not lines:
                raise RuntimeError((p.stdout[-400:], p.stderr[-400:]))
            return json.loads(lines[0][5:])
        except subprocess.TimeoutExpired:
            nv, nc = sizes[v]
            return dict(m=mm, variant=v, solver=s, status="TIMEOUT",
                        seconds=round(time.time() - t1, 1), vars=nv,
                        clauses=nc, model_check="", proof_bytes="",
                        note="killed at %d s cap" % timeout)

    with cf.ThreadPoolExecutor(max_workers=len(tasks)) as pool:
        futs = {pool.submit(one, t): t for t in tasks}
        for f in cf.as_completed(futs):
            try:
                res = f.result()
            except Exception as exc:                  # noqa: BLE001
                t = futs[f]
                res = dict(m=t[0], variant=t[1], solver=t[2], status="ERROR",
                           seconds=0.0, vars="", clauses="", model_check="",
                           proof_bytes="", note=str(exc)[:200])
            _append(_row(res))
            print("  m=%d %-6s %-18s %-13s %8.1fs"
                  % (res["m"], res["variant"], res["solver"], res["status"],
                     res["seconds"]), flush=True)
    return time.time() - t0


def write_families():
    with open(FAMFILE, "w") as fh:
        fh.write("T2 clause families and why each one is allowed\n")
        fh.write("classes: def = restatement of the definition, cons = "
                 "consequence of the definition (nothing lost),\n"
                 "         WLOG = normal form (one representative per "
                 "relabelling), CHOICE = frozen from paper/repo, WLOG not "
                 "proved here\n\n")
        for name, cls, why in FAMILY_NOTES:
            fh.write("%-30s %-10s %s\n" % (name, cls, why))
        fh.write("\nvariants:\n")
        for v, (r, b1, b2, fr) in sorted(VARIANTS.items()):
            fh.write("  %-6s |R|=%d |B|=%d |C|=%d frozen vertices=%s\n"
                     % (v, len(r), len(b1), len(b2), fr))
        fh.write("\nrowlex free vertex sets:\n")
        for m in (23, 24, 25, 26, 27, 28):
            for v in sorted(VARIANTS):
                fr = VARIANTS[v][3]
                fh.write("  m=%d %-6s free=%s\n"
                         % (m, v, [x for x in range(m) if x not in fr]))


def main(argv=None):
    if "--child" in (argv if argv is not None else sys.argv[1:]):
        a = (argv if argv is not None else sys.argv[1:])
        i = a.index("--child")
        return child_main(a[i + 1:i + 5])

    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", action="store_true")
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--main", action="store_true")
    ap.add_argument("--ms", default="")
    ap.add_argument("--variants", default="union,wlog")
    ap.add_argument("--solvers", default="cadical195,cadical195-proof,"
                                        "glucose42,mergesat3,maplechrono")
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--budget", type=int, default=3 * 3600)
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--child", nargs=4)
    a = ap.parse_args(argv)

    os.makedirs(LOGDIR, exist_ok=True)
    if a.meta:
        text = solver_banner()
        with open(METAFILE, "w") as fh:
            fh.write(text + "\n")
        print(text)
        if not (a.calibrate or a.main or a.ms):
            return 0
    write_families()
    if not os.path.exists(CSV) or a.fresh:
        with open(CSV, "w", newline="", encoding="utf-8") as fh:
            fh.write(CSV_HEADER)

    variants = a.variants.split(",")
    solvers = a.solvers.split(",")
    if a.calibrate:
        ms, budget, timeout = [23, 24, 25], 2 * 3600, min(a.timeout, 900)
    elif a.main:
        ms, budget, timeout = [26, 27, 28], a.budget, a.timeout
    else:
        ms = [int(x) for x in a.ms.split(",") if x]
        budget, timeout = a.budget, a.timeout
    t0 = time.time()
    for m in ms:
        left = budget - (time.time() - t0)
        if left < 120:
            print("[m=%d] budget exhausted (%ds left), stopping"
                  % (m, left), flush=True)
            break
        run_m(m, variants, solvers, int(min(timeout, left)))
    print("done in %.0fs" % (time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
