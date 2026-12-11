"""Machine-check the binary DRAT proofs written by lower.py with drat-trim.

lower.py does not save the CNF (it is rebuilt deterministically from
`lower.build(m, variant)`, same clauses in the same order), so this rebuilds it,
writes DIMACS, and runs drat-trim on the stored proof.

usage: python check_proofs.py [m ...]      (default: 26 27 28)
       python check_proofs.py --all
"""
import glob
import os
import re
import subprocess
import sys

import lower

HERE = os.path.dirname(os.path.abspath(__file__))
TRIM = os.path.join(HERE, "..", "tools-drat-trim", "drat-trim.exe")


def write_dimacs(m, variant, path):
    enc = lower.build(m, variant)
    with open(path, "w", encoding="ascii", newline="\n") as fh:
        nv = enc.nvars
        cl = []
        for c in enc.clause_stream():
            cl.append(c)
        fh.write("p cnf %d %d\n" % (nv, len(cl)))
        for c in cl:
            fh.write(" ".join(map(str, c)) + " 0\n")
    return nv, len(cl)


def cases(argv):
    if "--all" in argv:
        out = []
        for p in sorted(glob.glob(os.path.join(HERE, "lower_*_cadical.drat.bin"))):
            mm = re.match(r"lower_(\d+)_(\w+)_cadical\.drat\.bin$",
                          os.path.basename(p))
            out.append((int(mm.group(1)), mm.group(2), p))
        return out
    ms = [int(a) for a in argv if a.isdigit()]
    out = []
    for m in ms or [26, 27, 28]:
        for variant in ("wlog", "union"):
            p = os.path.join(HERE, "lower_%d_%s_cadical.drat.bin" % (m, variant))
            if os.path.exists(p):
                out.append((m, variant, p))
    return out


def main(argv):
    if not os.path.exists(TRIM):
        print("drat-trim not built at", TRIM)
        return 1
    rows = []
    for m, variant, proof in cases(argv):
        cnf = os.path.join(HERE, "cnf_%d_%s.cnf" % (m, variant))
        nv, nc = write_dimacs(m, variant, cnf)
        t0 = __import__("time").time()
        r = subprocess.run([TRIM, cnf, proof, "-b"],
                           capture_output=True, text=True, timeout=3600)
        dt = __import__("time").time() - t0
        out = (r.stdout + r.stderr).strip().replace("\r", "")
        verified = ("s VERIFIED" in out) or ("VERIFIED" in out.splitlines()[-1:][0]
                                             if out.splitlines() else False)
        core = [ln for ln in out.splitlines()
                if ln.startswith("c ") or ln.startswith("s ")]
        print("[m=%d %s] %d vars %d clauses, proof %d bytes, drat-trim %.1f s"
              % (m, variant, nv, nc, os.path.getsize(proof), dt))
        for ln in core:
            print("   " + ln)
        print("   exit=%d verified=%s" % (r.returncode, verified))
        rows.append((m, variant, nv, nc, os.path.getsize(proof),
                     "VERIFIED" if verified else "NOT-VERIFIED", round(dt, 1)))
    path = os.path.join(HERE, "results_T2_drat.txt")
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        if new:
            fh.write("m,variant,vars,clauses,proof_bytes,drat_trim,seconds\n")
        for r in rows:
            fh.write("%d,%s,%d,%d,%d,%s,%.1f\n" % r)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
