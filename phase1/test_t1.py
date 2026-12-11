"""T1 of research/STEP09_C15.md: reproduce the published results.

  (1) the 1024-point representation (paper Section 2 / repo 32_65-VICTORY.txt)
      is accepted by check.py AND by the group SAT encoding (assignment plugged
      in, every clause evaluated);
  (2) check.py rejects 3 deliberately broken versions;
  (3) the point encoding for m = 17..25 (timeout 20 min each) is UNSAT, as the
      paper claims (Lemmas 19, 21, 22);
  (4) any SAT model is passed through check.py before being reported.

Results are appended to results_T1.txt as soon as each case finishes, so a
stopped run keeps its data.  Solver: CaDiCaL 1.9.5 (python-sat Cadical195).

Usage:
    python test_t1.py                # full run, steps 1-3
    python test_t1.py --point M VAR  # internal: one point case (child process)
"""
import json
import os
import subprocess
import sys
import time

import numpy as np

import check
import encode

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_T1.txt")
SOLVER_NAME = "CaDiCaL 1.9.5 (python-sat 1.9.dev26 Cadical195)"
POINT_TIMEOUT = 20 * 60          # 20 minutes per m, per HARD TIME RULE


def emit(line=""):
    with open(RESULTS, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def header(title):
    emit()
    emit("=" * 78)
    emit(title)
    emit("=" * 78)


# --------------------------------------------------------------- step 1 and 2
def matrix_from_partition(grp, R, B, C):
    els = grp.elements()
    at = {e: i for i, e in enumerate(els)}
    col = {}
    for S, c in ((R, 0), (B, 1), (C, 2)):
        for x in S:
            col[at[x]] = c
    m = len(els)
    mat = np.zeros((m, m), dtype=np.int16)
    for i, x in enumerate(els):
        for j, y in enumerate(els):
            if i != j:
                mat[i, j] = col[at[grp.sub(y, x)]]
    return mat


def step1():
    header("STEP 1 - the published 1024-point representation "
           "((Z/2Z)^10, paper Section 2)")
    grp, R, B, C = check.rep_1024()
    repo_b = {int(x) for x in open(os.path.join(
        os.path.dirname(RESULTS), "repo", "32_65-VICTORY.txt")).read().split()}
    emit("  light-blue set from repo/32_65-VICTORY.txt: %d elements, "
         "identical to the paper's printed list: %s"
         % (len(repo_b), repo_b == set(check.B1024)))
    emit("  partition of G-{0}: |R|=%d |B|=%d |C|=%d"
         % (len(R), len(B), len(C)))

    t0 = time.time()
    ok, fails, _ = check.check_partition(grp, R, B, C)
    emit("  check.py on the Cayley colouring of 1024 points: ok=%s (%.1fs)"
         % (ok, time.time() - t0))
    for f in fails[:5]:
        emit("    " + f)

    t0 = time.time()
    enc = encode.GroupEncoding([2] * 10)
    st = enc.stats()
    emit("  group encoding: order=%d orbits=%d colour vars=%d aux vars=%d "
         "clauses=%d" % (st["order"], st["orbits"], st["colour_vars"],
                         st["aux_vars"], st["clauses"]))
    ok2, st2, viol = encode.verify_group_assignment(enc, R, B, C)
    emit("  every clause evaluated under the plugged-in assignment: ok=%s "
         "(%d clauses, %d families, %.1fs)"
         % (ok2, st2["clauses_checked"], st2["families_checked"],
            time.time() - t0))
    for v in viol[:5]:
        emit("    violation in family %s: %s" % v)
    emit("  RESULT step1: %s" % ("PASS" if (ok and ok2) else "FAIL"))
    return (ok and ok2), grp, R, B, C


# --------------------------------------------------------------------- step 2
def step2(grp, R, B, C):
    header("STEP 2 - check.py must reject 3 deliberately broken versions")
    allok = True

    # (a) point colouring: turn a red edge of a blue-blue-red triangle blue,
    #     creating an all-blue (here b-b-b resp. b-b-c) triangle
    mat = matrix_from_partition(grp, R, B, C)
    m = grp.order
    broken = None
    for i in range(m):
        for j in range(i + 1, m):
            if mat[i, j] == 0:
                continue
            for k in range(m):
                if k in (i, j):
                    continue
                if mat[i, k] != 0 and mat[j, k] == 0:
                    broken = mat.copy()
                    broken[j, k] = broken[k, j] = mat[i, j]
                    why = ("edges (%d,%d) and (%d,%d) blue, (%d,%d) was red and "
                           "is recoloured %s" % (i, j, i, k, j, k,
                                                 "bc"[mat[i, j] - 1]))
                    break
            if broken is not None:
                break
        if broken is not None:
            break
    ok, fails = check.check_matrix(broken)
    emit("  (a) point matrix, forced forbidden (all-blue) triangle: "
         "rejected=%s  %s" % (not ok, fails[0] if fails else ""))
    emit("      %s" % why)
    allok &= not ok

    # (b) group partition: move one element of B into R (partition intact,
    #     symmetry intact, but the sum conditions / needs break)
    x = sorted(B)[0]
    ok, fails, _ = check.check_partition(grp, R | {x}, B - {x}, C)
    emit("  (b) group partition, one element moved B -> R: rejected=%s  %s"
         % (not ok, fails[0] if fails else ""))
    allok &= not ok

    # (c) group partition: move one element of C into B (breaks sum-freeness
    #     of B or a c+c=c need)
    y = sorted(C)[0]
    try:
        ok, fails, _ = check.check_partition(grp, R, B | {y}, C - {y})
        msg = fails[0] if fails else ""
    except Exception as exc:                                # uncovered element
        ok, msg = False, "checker raised %s" % exc
    emit("  (c) group partition, one element moved C -> B: rejected=%s  %s"
         % (not ok, msg))
    allok &= not ok

    emit("  controls: the untouched partition is still accepted: %s"
         % check.check_partition(grp, R, B, C)[0])
    emit("  RESULT step2: %s" % ("PASS" if allok else "FAIL"))
    return allok


# --------------------------------------------------------------------- step 3
def point_case(m, variant):
    """Child process: solve one point case; print one JSON line."""
    from pysat.solvers import Cadical195
    kw = (dict(symbreak=True, precolor=False) if variant == "plain"
          else dict(symbreak=False, precolor=True))
    t0 = time.time()
    enc = encode.PointEncoding(m, **kw)
    cnf = enc.to_cnf()
    tbuild = time.time() - t0
    with Cadical195(bootstrap_with=cnf.clauses) as s:
        sat = s.solve()
        stats = s.accum_stats()
        model = s.get_model() if sat else None
    out = dict(m=m, variant=variant, status="SAT" if sat else "UNSAT",
               seconds=round(time.time() - t0, 1), build_seconds=round(tbuild, 1),
               vars=enc.nvars, clauses=enc.nclauses(),
               conflicts=stats.get("conflicts"), solver=SOLVER_NAME)
    if sat:
        out["matrix"] = enc.matrix_from_model(model)
    print("JSON " + json.dumps(out), flush=True)


def step3():
    header("STEP 3 - point encoding, m = 17..25 (paper Lemmas 19, 21, 22: "
           "all UNSAT)")
    emit("  variants: 'plain' = encoding + its own symmetry breaking "
         "(SB1 edge(0,1) red, SB2 neighbourhood of 0 sorted by colour);")
    emit("            'repo'  = encoding + the repository's frozen Figure 3/5 "
         "configuration (repo/'SAT solver 32_65.ipynb'), which is incompatible "
         "with SB2 and is therefore used alone.")
    emit("  timeout: %d s per (m, variant); solver %s" % (POINT_TIMEOUT,
                                                          SOLVER_NAME))
    emit("  %-3s %-6s %-7s %8s %7s %8s %s"
         % ("m", "var", "status", "seconds", "vars", "clauses", "model check"))
    rows = []
    for m in range(17, 26):
        for variant in ("plain", "repo"):
            t0 = time.time()
            try:
                p = subprocess.run([sys.executable, os.path.abspath(__file__),
                                    "--point", str(m), variant],
                                   capture_output=True, text=True,
                                   timeout=POINT_TIMEOUT)
                line = [l for l in p.stdout.splitlines()
                        if l.startswith("JSON ")]
                if not line:
                    raise RuntimeError(p.stdout[-800:] + p.stderr[-800:])
                res = json.loads(line[0][5:])
            except subprocess.TimeoutExpired:
                res = dict(m=m, variant=variant, status="TIMEOUT",
                           seconds=round(time.time() - t0, 1), vars="",
                           clauses="", model_check="")
            checkmsg = ""
            if res.get("status") == "SAT":
                ok, fails = check.check_matrix(res["matrix"])
                checkmsg = ("check.py accepts the model" if ok
                            else "check.py REJECTS the model: %s" % fails[0])
                res["model_ok"] = ok
            emit("  %-3d %-6s %-7s %8s %7s %8s %s"
                 % (res["m"], res["variant"], res["status"], res["seconds"],
                    res["vars"], res["clauses"], checkmsg))
            rows.append(res)
    return rows


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "--point":
        point_case(int(sys.argv[2]), sys.argv[3])
        return

    if os.path.exists(RESULTS):
        os.remove(RESULTS)
    emit("T1 -- reproduce Alm et al., arXiv:1911.00620v3, for relation "
         "algebra 32_65 (= A_2)")
    emit("python %s, numpy %s, python-sat %s"
         % (sys.version.split()[0], np.__version__,
            __import__("pysat").__version__))
    emit("all times are wall clock on one machine, one process")
    t0 = time.time()

    ok1, grp, R, B, C = step1()
    ok2 = step2(grp, R, B, C)
    rows = step3()

    header("SUMMARY")
    emit("  step 1 (1024 representation accepted by checker and encoding): %s"
         % ("PASS" if ok1 else "FAIL"))
    emit("  step 2 (3 broken versions rejected): %s" % ("PASS" if ok2 else "FAIL"))
    unsat = [r["m"] for r in rows if r["status"] == "UNSAT"]
    sat = [(r["m"], r["variant"]) for r in rows
           if r["status"] == "SAT" and r.get("model_ok")]
    timeouts = [(r["m"], r["variant"]) for r in rows if r["status"] == "TIMEOUT"]
    emit("  step 3: UNSAT for m = %s" % unsat)
    emit("           TIMEOUT for (m,variant) = %s" % timeouts)
    emit("           SAT models (verified by check.py) = %s" % sat)
    paper = list(range(17, 26))
    emit("  comparison with the paper (17..25 all UNSAT): %s"
         % ("consistent for every finished case"
            if set(unsat) == set(paper) and not sat and not timeouts
            else "differs -- see rows above"))
    emit("  total wall clock: %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
