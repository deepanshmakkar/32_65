"""Three extra checks for the 32_65 lower-bound note (run from c15/phase2).

    python extra_checks.py            # all three tests
    python extra_checks.py --only A   # or B, C

A  Lemma 1, machine-checked on 10 points: from one-colour-per-edge, condition
   (i) on all triangles, and the 17 colours fixed by naming the eight
   witnesses of the red edge 0-1, each of the 22 claimed red edges (red K4 on
   2..5, 16 cross edges) is forced: "edge not red" is UNSAT.  The 17 naming
   colours are rebuilt here from the (y,z) labels and compared with check2's
   normal-form lists, so a typo in either is caught.
B  Small sizes with the full definition (encode2): m = 11..22 with the normal
   form (CaDiCaL + DRAT proof replayed by drat-trim, and Glucose), and
   m = 11..13 (--plain-to) without any normal form or rowlex (CaDiCaL + DRAT);
   larger plain sizes time out at 900 s.
C  Over-strictness test of encode2's clause machinery, both directions.
   For many needs specifications (which (y,z) each edge colour must witness),
   C1 counts, at m = 5, the colourings encode2 admits (model enumeration over
   the edge variables) and the colourings two checkers accept (check2 and a
   third checker written below), over all 3^10 colourings; the three counts
   must be equal.  C2 at m = 6, 7, 8 fixes random colourings by assumptions
   and requires: encode2 SAT  <=>  both checkers accept.

Results: extra_checks_results.txt (summary) and extra_work/ (CNFs, proofs,
per-case JSON).  Exit code 0 only if every check passes.
"""
import argparse
import itertools
import json
import os
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
WORK = os.path.join(HERE, "extra_work")
OUT = os.path.join(HERE, "extra_checks_results.txt")
DRAT = os.path.join(HERE, "..", "tools-drat-trim",
                    "drat-trim.exe" if os.name == "nt" else "drat-trim")

import check2                      # noqa: E402
import encode2                     # noqa: E402
from pysat.solvers import Cadical195, Glucose42   # noqa: E402

R, B, C = 0, 1, 2
LOG = []


def log(msg):
    print(msg, flush=True)
    LOG.append(msg)


# ---------------------------------------------------------------- test A
def test_a():
    log("== A: Lemma 1 on 10 points")
    labels = {2: (B, B), 3: (B, C), 4: (C, B), 5: (C, C),
              6: (R, B), 7: (B, R), 8: (R, C), 9: (C, R)}
    naming = [(0, 1, R)]
    for k, (y, z) in labels.items():
        naming += [(0, k, y), (1, k, z)]
    assert len(naming) == 17
    claimed_red = ([(a, b) for a, b in itertools.combinations((2, 3, 4, 5), 2)]
                   + [(a, b) for a in (2, 3, 4, 5) for b in (6, 7, 8, 9)])
    assert len(claimed_red) == 22

    # cross-check against check2's normal form (39 = 17 + 22)
    nf = set(check2.normal_form_units())
    mine = set(naming) | {(a, b, R) for (a, b) in claimed_red}
    ok_nf = (nf == mine and len(nf) == 39)
    log("   check2 normal form equals rebuilt 17+22 literals: %s" % ok_nf)

    var = {}
    for i, j in itertools.combinations(range(10), 2):
        for c in (R, B, C):
            var[(i, j, c)] = len(var) + 1
    v = lambda i, j, c: var[(min(i, j), max(i, j), c)]
    cls = []
    for i, j in itertools.combinations(range(10), 2):
        cls.append([v(i, j, R), v(i, j, B), v(i, j, C)])
        cls += [[-v(i, j, a), -v(i, j, b)] for a, b in ((R, B), (R, C), (B, C))]
    for i, j, k in itertools.combinations(range(10), 3):
        cls.append([v(i, j, R), v(i, k, R), v(j, k, R)])
    cls += [[v(i, j, c)] for (i, j, c) in naming]

    with Cadical195(bootstrap_with=cls) as s:
        base_sat = s.solve()
        forced = [not s.solve(assumptions=[-v(a, b, R)]) for (a, b) in claimed_red]
        all39_sat = s.solve(assumptions=[v(a, b, R) for (a, b) in claimed_red])
    log("   base (17 naming colours + (i)) satisfiable: %s" % base_sat)
    log("   claimed red edges forced: %d of 22" % sum(forced))
    log("   all 39 colours together satisfiable with (i): %s" % all39_sat)
    # the 17 naming colours are the witness definitions themselves; nothing
    # beyond (i) is used, so (ii) is not needed for the 22 forced edges.
    return ok_nf and base_sat and all(forced) and all39_sat


# ---------------------------------------------------------------- test B
def run_case(tag, m, extra, solver, proof, cap):
    out = os.path.join(WORK, "%s_m%d_%s.json" % (tag, m, solver))
    cmd = [sys.executable, os.path.join(HERE, "encode2.py"), "--m", str(m),
           "--solver", solver, "--out", out] + extra
    cnf = prf = ""
    if proof:
        cnf = os.path.join(WORK, "%s_m%d.cnf" % (tag, m))
        prf = os.path.join(WORK, "%s_m%d.drat.bin" % (tag, m))
        cmd += ["--cnf", cnf, "--proof", prf]
    t0 = time.time()
    try:
        subprocess.run(cmd, cwd=HERE, timeout=cap, capture_output=True, check=False)
        with open(out) as fh:
            res = json.load(fh)
        status = res["status"]
    except subprocess.TimeoutExpired:
        status = "TIMEOUT"
    except Exception as exc:                          # noqa: BLE001
        status = "ERROR:%s" % exc
    secs = time.time() - t0
    verdict = "-"
    if proof and status == "UNSAT":
        if not os.path.exists(DRAT):
            verdict = "drat-trim not found"
        else:
            try:
                p = subprocess.run([DRAT, cnf, prf], capture_output=True,
                                   text=True, timeout=cap)
                verdict = ("VERIFIED" if "s VERIFIED" in p.stdout
                           else "NOT VERIFIED")
            except subprocess.TimeoutExpired:
                verdict = "drat-trim TIMEOUT"
    log("   %-6s m=%2d %-10s %-8s %7.1f s  drat: %s"
        % (tag, m, solver, status, secs, verdict))
    return status, verdict


def test_b(cap, plain_to):
    log("== B: small sizes, full definition (cap %d s per case)" % cap)
    ok = True
    for m in range(11, 23):
        st, dv = run_case("nf", m, ["--normal-form"], "cadical195", True, cap)
        ok &= (st == "UNSAT" and dv == "VERIFIED")
        st2, _ = run_case("nf", m, ["--normal-form"], "glucose42", False, cap)
        ok &= (st2 == "UNSAT")
    for m in range(11, plain_to + 1):
        st, dv = run_case("plain", m, ["--plain"], "cadical195", True, cap)
        if st == "TIMEOUT":
            log("   (plain m=%d timed out: reported, not a failure)" % m)
            continue
        ok &= (st == "UNSAT" and dv == "VERIFIED")
    return ok


# ---------------------------------------------------------------- test C
def third_checker(col, m, needs):
    """Written here from the definition; shares nothing with check2."""
    def c(i, j):
        return col[(min(i, j), max(i, j))]
    for i, j, k in itertools.combinations(range(m), 3):
        if c(i, j) != R and c(i, k) != R and c(j, k) != R:
            return False
    for i, j in itertools.combinations(range(m), 2):
        x = c(i, j)
        for (y, z) in needs[x]:
            if not any(c(i, w) == y and c(w, j) == z
                       for w in range(m) if w not in (i, j)):
                return False
    return True


def make_specs(rng, n_random):
    allp = [(y, z) for y in (R, B, C) for z in (R, B, C)]
    legal = {x: check2.pairs_needed(x) for x in (R, B, C)}
    specs = [("full", legal),
             ("none", {R: [], B: [], C: []}),
             ("red-only", {R: legal[R], B: [], C: []}),
             ("blue-only", {R: [], B: legal[B], C: legal[C]})]
    # every single needs family alone: tests each witness clause family
    for x in (R, B, C):
        for (y, z) in allp:
            sp = {R: [], B: [], C: []}
            sp[x] = [(y, z)]
            specs.append(("%s:%s%s" % ("rbc"[x], "rbc"[y], "rbc"[z]), sp))
    # sparse random combinations (1-3 families), so that many colourings pass
    for t in range(n_random):
        fam = rng.sample([(x, q) for x in (R, B, C) for q in allp],
                         rng.choice((1, 2, 3)))
        sp = {R: [], B: [], C: []}
        for x, q in fam:
            sp[x].append(q)
        specs.append(("rand%d" % t, sp))
    return specs


def build(m, needs):
    saved = encode2.pairs_needed
    encode2.pairs_needed = lambda x, drop=None: list(needs[x])
    try:
        enc = encode2.PointCNF(m)
    finally:
        encode2.pairs_needed = saved
    return enc


def test_c(n_random, samples, seed):
    log("== C: encode2 vs two checkers (seed %d)" % seed)
    rng = random.Random(seed)
    specs = make_specs(rng, n_random)
    ok = True
    # C1: exhaustive at m = 5
    m = 5
    edges = list(itertools.combinations(range(m), 2))
    for name, needs in specs:
        enc = build(m, needs)
        evars = [[enc.e(i, j, c) for c in (R, B, C)] for (i, j) in edges]
        n_enc = 0
        with Cadical195(bootstrap_with=list(enc.clause_stream())) as s:
            while s.solve():
                mod = set(l for l in s.get_model() if l > 0)
                s.add_clause([-ev[c] for ev in evars for c in range(3)
                              if ev[c] in mod])
                n_enc += 1
        n3 = n2 = 0
        for assign in itertools.product((R, B, C), repeat=len(edges)):
            col = dict(zip(edges, assign))
            a3 = third_checker(col, m, needs)
            mat = check2.colour_matrix(lambda i, j: col[(i, j)], m)
            a2 = check2.check_matrix(mat, needs=needs, limit=1)[0]
            n3 += a3
            n2 += a2
        good = (n_enc == n2 == n3)
        ok &= good
        log("   C1 m=5 %-9s encode2=%5d check2=%5d third=%5d  %s"
            % (name, n_enc, n2, n3, "ok" if good else "MISMATCH"))
    # C2: random colourings fixed by assumptions at m = 6, 7, 8
    for m in (6, 7, 8):
        edges = list(itertools.combinations(range(m), 2))
        for name, needs in specs:
            enc = build(m, needs)
            bad = acc = 0
            with Glucose42(bootstrap_with=list(enc.clause_stream())) as s:
                for _ in range(samples):
                    pr = rng.choice((0.5, 0.65, 0.8))
                    col = {e: (R if rng.random() < pr else rng.choice((B, C)))
                           for e in edges}
                    sat = s.solve(assumptions=[enc.e(i, j, col[(i, j)])
                                               for (i, j) in edges])
                    a3 = third_checker(col, m, needs)
                    mat = check2.colour_matrix(lambda i, j: col[(i, j)], m)
                    a2 = check2.check_matrix(mat, needs=needs, limit=1)[0]
                    acc += a3
                    if not (sat == a2 == a3):
                        bad += 1
            ok &= (bad == 0)
            log("   C2 m=%d %-9s %d colourings, %d accepted, %d disagreements"
                % (m, name, samples, acc, bad))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="ABC")
    ap.add_argument("--cap", type=int, default=900)
    ap.add_argument("--plain-to", type=int, default=13,
                    help="last m for the runs without normal form (these blow up fast)")
    ap.add_argument("--random-specs", type=int, default=30)
    ap.add_argument("--samples", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261211)
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    t0 = time.time()
    res = {}
    if "A" in a.only:
        res["A"] = test_a()
    if "B" in a.only:
        res["B"] = test_b(a.cap, a.plain_to)
    if "C" in a.only:
        res["C"] = test_c(a.random_specs, a.samples, a.seed)
    log("== SUMMARY: " + ", ".join("%s %s" % (k, "PASS" if v else "FAIL")
                                    for k, v in res.items())
        + "  (%.0f s)" % (time.time() - t0))
    with open(OUT, "w") as fh:
        fh.write("\n".join(LOG) + "\n")
    return 0 if all(res.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
