"""Ablation for T2: how much of the speed-up comes from the rowlex family?

Each case is a child process (CaDiCaL cannot be interrupted), so a slow case is
killed at the timeout and reported as TIMEOUT.

usage: python ablate.py [--ms 26,29,31] [--timeout 900] [--variant union]
"""
import argparse
import json
import os
import subprocess
import sys
import time

import lower

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "results_T2_ablation.csv")
HEADER = "m,variant,rowlex,solver,status,seconds,vars,clauses\n"


def child(m, variant, rowlex, solverkey):
    import pysat.solvers as pss
    enc = lower.build(int(m), variant, rowlex=(rowlex == "1"))
    cnf = enc.to_cnf()
    cls = getattr(pss, lower.SOLVERS[solverkey])
    solver = cls()
    t0 = time.time()
    for c in cnf.clauses:
        solver.add_clause(c)
    sat = solver.solve()
    dt = time.time() - t0
    solver.delete()
    print("JSON " + json.dumps(dict(
        m=int(m), variant=variant, rowlex=rowlex, solver=solverkey,
        status="SAT" if sat else "UNSAT", seconds=round(dt, 1),
        vars=enc.nvars, clauses=len(cnf.clauses))), flush=True)
    return 0


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ms", default="26,29,31")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--variant", default="union")
    ap.add_argument("--solvers", default="cadical195,glucose42")
    ap.add_argument("--child", nargs=4)
    a = ap.parse_args(argv)
    if a.child:
        return child(*a.child)
    if not os.path.exists(CSV):
        with open(CSV, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(HEADER)
    t_all = time.time()
    for m in [int(x) for x in a.ms.split(",") if x.strip()]:
        for rowlex in ("1", "0"):
            for key in [s for s in a.solvers.split(",") if s.strip()]:
                t0 = time.time()
                try:
                    r = subprocess.run(
                        [sys.executable, os.path.abspath(__file__), "--child",
                         str(m), a.variant, rowlex, key],
                        capture_output=True, text=True, timeout=a.timeout)
                    line = [ln for ln in r.stdout.splitlines()
                            if ln.startswith("JSON ")]
                    res = json.loads(line[-1][5:]) if line else None
                except subprocess.TimeoutExpired:
                    res = None
                if res is None:
                    row = (m, a.variant, rowlex, key, "TIMEOUT",
                           round(time.time() - t0, 1), "", "")
                else:
                    row = (m, a.variant, rowlex, key, res["status"],
                           res["seconds"], res["vars"], res["clauses"])
                with open(CSV, "a", encoding="utf-8", newline="\n") as fh:
                    fh.write("%d,%s,%s,%s,%s,%.1f,%s,%s\n" % row)
                    fh.flush()
                print("  m=%d rowlex=%s %-12s %-7s %7.1fs"
                      % (m, rowlex, key, row[4], row[5]), flush=True)
    print("done in %.0f s" % (time.time() - t_all))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
