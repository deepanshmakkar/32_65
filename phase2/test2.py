"""T1 driver: independent re-implementation, cross-checks and normal-form runs.

Run from `c15/phase2/` with plain `python test2.py`.  Writes `results_T1.txt`
incrementally (one block per finished case) and logs to `logs/T1.log`.

What it does (the four T1 tests of research/STEP10_C15P2.md):

1. `check2.check_matrix` vs phase 1's checker (`c15/phase1/check.py`, executed
   as an external process -- it is never imported by a phase-2 module) on
   20000 pseudo-random colourings of K_m, m = 4..12, and on the 1024-point
   representation rebuilt from `c15/phase1/repo/32_65-VICTORY.txt`.
2. SAT sanity.  The literal test (drop ONE needs family (x,(y,z))) is run
   first and reported as found: every one of the nine families is still UNSAT
   at m = 10, so no models exist to check.  The sanity test therefore uses the
   relaxation that does produce models (all nine needs families of the red
   edges dropped, `--drop-colour r`), finds a model for every m = 8..20 and
   confirms it with check2 (relaxed needs) and with phase 1's checker (which
   must report violations of the red needs and nothing else).
3. The 1024-point representation, relabelled so that the normal form holds,
   satisfies all 39 normal-form literals, and both checkers accept it.
4. `encode2.py` with the normal form at m = 23..34 (CaDiCaL, 30 min cap each,
   rowlex on) and at m = 23..28 without rowlex; compared with phase 1's
   `wlog` results.  Also a brute-force test of the rowlex clause family.
"""
import json
import os
import subprocess
import sys
import time

import check2
from encode2 import PointCNF

HERE = os.path.dirname(os.path.abspath(__file__))
PHASE1 = os.path.join(os.path.dirname(HERE), "phase1")
CHECK1 = os.path.join(PHASE1, "check.py")
REPO = os.path.join(PHASE1, "repo", "32_65-VICTORY.txt")
RESULTS = os.path.join(HERE, "results_T1.txt")
LOG = os.path.join(HERE, "logs", "T1_phase2.log")
CAP = 1800            # per solver call, seconds (T1 asks for 30 min)
RED, B1, B2 = 0, 1, 2

ORACLE_SRC = r"""
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("p1check", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
mats = json.load(open(sys.argv[2]))
out = []
for mat in mats:
    ok, fails = mod.check_matrix(mat)
    out.append([bool(ok), list(fails)[:3]])
json.dump(out, open(sys.argv[3], "w"))
"""


def out(line=""):
    with open(RESULTS, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    print(line, flush=True)


def log(line):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), line))
    print(line, flush=True)


def phase1_verdicts(mats):
    """Run phase 1's checker on a batch of matrices, in its own process."""
    d = os.path.join(HERE, "_tmp_oracle")
    os.makedirs(d, exist_ok=True)
    fp_in = os.path.join(d, "mats.json")
    fp_out = os.path.join(d, "verdicts.json")
    with open(fp_in, "w") as fh:
        json.dump(mats, fh)
    subprocess.run([sys.executable, "-c", ORACLE_SRC, CHECK1, fp_in, fp_out],
                   check=True)
    with open(fp_out) as fh:
        return json.load(fh)


# ----------------------------------------------------------------- 1024 rep
def rep_1024():
    """Cayley colouring of (Z/2Z)^10 rebuilt from phase 1's repo file."""
    with open(REPO) as fh:
        light = [int(t) for t in fh.read().split()]
    assert len(light) == 88, len(light)
    B = set(light)
    R = {x ^ y for x in B for y in B} - {0}
    C = set(range(1, 1024)) - R - B
    assert len(R) + len(B) + len(C) == 1023

    def col(x):
        if x in R:
            return RED
        if x in B:
            return B1
        return B2

    m = 1024
    mat = [[-1] * m for _ in range(m)]
    for i in range(m):
        for j in range(i + 1, m):
            mat[i][j] = mat[j][i] = col(i ^ j)
    return mat


def relabel_to_normal_form(mat):
    """Permutation p with p[0],p[1] a red edge and p[2..9] its eight
    witnesses for (b,b),(b,c),(c,b),(c,c),(r,b),(b,r),(r,c),(c,r)."""
    m = len(mat)
    pair_order = [(B1, B1), (B1, B2), (B2, B1), (B2, B2),
                  (RED, B1), (B1, RED), (RED, B2), (B2, RED)]
    for u in range(m):
        for v in range(u + 1, m):
            if mat[u][v] != RED:
                continue
            wit = []
            ok = True
            for (y, z) in pair_order:
                w = next((w for w in range(m)
                          if w != u and w != v and mat[u][w] == y
                          and mat[w][v] == z), None)
                if w is None or w in wit:
                    ok = False
                    break
                wit.append(w)
            if not ok:
                continue
            p = [u, v] + wit + [x for x in range(m) if x not in ([u, v] + wit)]
            return p, (u, v), wit
    raise AssertionError("no red edge with eight distinct witnesses")


def permute(mat, p):
    m = len(mat)
    new = [[-1] * m for _ in range(m)]
    for i in range(m):
        for j in range(i + 1, m):
            new[i][j] = new[j][i] = mat[p[i]][p[j]]
    return new


# -------------------------------------------------------------------- test 1
def _random_colouring(rnd, m):
    mat = [[-1] * m for _ in range(m)]
    for i in range(m):
        for j in range(i + 1, m):
            c = rnd.randrange(3)
            mat[i][j] = mat[j][i] = c
    return mat


def _structured_colouring(rnd, m):
    """Condition (i) holds by construction: the non-red edges form a random
    bipartite graph (so no all-blue triangle), coloured b or c at random."""
    side = [rnd.randrange(2) for _ in range(m)]
    mat = [[-1] * m for _ in range(m)]
    for i in range(m):
        for j in range(i + 1, m):
            if side[i] != side[j] and rnd.random() < 0.8:
                c = 1 + rnd.randrange(2)
            else:
                c = 0
            mat[i][j] = mat[j][i] = c
    return mat


def test1(seed=20261210, nrand=20000, nstruct=5000):
    import random
    rnd = random.Random(seed)
    mats, ms = [], []
    for t in range(nrand):
        m = 4 + (t % 9)
        mats.append(_random_colouring(rnd, m))
        ms.append(m)
    smats, sms = [], []
    for t in range(nstruct):
        m = 4 + (t % 9)
        smats.append(_structured_colouring(rnd, m))
        sms.append(m)
    rep = rep_1024()
    t0 = time.time()
    mine = [check2.check_matrix(mat) for mat in mats]
    t_mine = time.time() - t0
    t0 = time.time()
    smine = [check2.check_matrix(mat) for mat in smats]
    t_smine = time.time() - t0
    t0 = time.time()
    theirs = phase1_verdicts(mats + smats + [rep])
    t_theirs = time.time() - t0
    t0 = time.time()
    mine_rep = check2.check_matrix(rep)
    t_mine_rep = time.time() - t0
    sbad = [(t, sms[t], smats[t], smine[t], theirs[nrand + t])
            for t in range(nstruct)
            if bool(smine[t][0]) != bool(theirs[nrand + t][0])]

    bad = [(t, ms[t], mats[t], mine[t], theirs[t]) for t in range(nrand)
           if bool(mine[t][0]) != bool(theirs[t][0])]
    nok = sum(1 for r in mine if r[0])
    out("")
    out("## Test 1 -- check2 vs phase 1 checker, random colourings")
    out("")
    out("| item | value |")
    out("|---|---|")
    out("| random colourings | %d (m = 4..12, seed %d, uniform colours) |"
        % (nrand, seed))
    out("| accepted by check2 | %d |" % nok)
    out("| accepted by phase 1 checker | %d |" % sum(1 for r in theirs[:nrand] if r[0]))
    out("| disagreements | %d |" % len(bad))
    out("| time check2 / phase 1 | %.1f s / %.1f s |" % (t_mine, t_theirs))
    out("| condition-(i)-satisfying random colourings (extra) | %d |" % nstruct)
    out("| accepted by check2 / phase 1 (extra) | %d / %d |"
        % (sum(1 for r in smine if r[0]),
           sum(1 for r in theirs[nrand:nrand + nstruct] if r[0])))
    out("| disagreements (extra) | %d |" % len(sbad))
    out("| time check2 / phase 1 (extra) | %.1f s / %.1f s |"
        % (t_smine, t_theirs))
    out("| 1024-point rep: check2 | %s |" % ("ACCEPT" if mine_rep[0] else "REJECT"))
    out("| 1024-point rep: phase 1 | %s |"
        % ("ACCEPT" if theirs[nrand + nstruct][0] else "REJECT"))
    out("| 1024-point rep: time check2 | %.1f s |" % t_mine_rep)
    for (t, m, mat, a, b) in (bad + sbad)[:5]:
        out("")
        out("**DISAGREEMENT** sample %d, m = %d: check2 says %s (%s), phase 1 "
            "says %s (%s).  Matrix:" % (t, m, a[0], a[1][:2], b[0], b[1][:2]))
        out("")
        out("```")
        for row in mat:
            out(" ".join(str(v) for v in row))
        out("```")
    if mine_rep[0] != theirs[nrand + nstruct][0]:
        out("")
        out("**DISAGREEMENT on the 1024-point representation**: check2 %s, "
            "phase 1 %s" % (mine_rep, theirs[nrand + nstruct]))
    log("test1 done: %d random + %d structured, %d disagreements, rep "
        "check2=%s phase1=%s"
        % (nrand, nstruct, len(bad) + len(sbad), mine_rep[0],
           theirs[nrand + nstruct][0]))
    return (not bad and not sbad
            and mine_rep[0] == theirs[nrand + nstruct][0])


# -------------------------------------------------------------------- test 2
def run_case(m, extra, solver="cadical195", cap=CAP, tag="case"):
    """One solver case in a child process, killed from outside at `cap`."""
    fp = os.path.join(HERE, "_tmp_oracle", "case_%s_%d.json" % (tag, m))
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    if os.path.exists(fp):
        os.remove(fp)
    cmd = [sys.executable, os.path.join(HERE, "encode2.py"), "--m", str(m),
           "--solver", solver, "--out", fp] + extra
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=HERE, timeout=cap,
                           capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        return {"m": m, "status": "TIMEOUT", "seconds": round(cap, 1),
                "vars": "", "clauses": "", "extra": " ".join(extra)}
    dt = round(time.time() - t0, 1)
    if not os.path.exists(fp):
        return {"m": m, "status": "ERROR", "seconds": dt, "vars": "",
                "clauses": "", "note": (p.stderr or p.stdout)[-300:],
                "extra": " ".join(extra)}
    with open(fp) as fh:
        d = json.load(fh)
    d["seconds"] = dt
    d["extra"] = " ".join(extra)
    return d


def test2():
    out("")
    out("## Test 2 -- SAT sanity of the encoding")
    out("")
    out("Literal T1 request first: condition (ii) dropped for ONE family")
    out("(x, (y,z)); all nine choices with x = red, m = 10, CaDiCaL, 300 s cap.")
    out("")
    out("| dropped family | m | status | seconds |")
    out("|---|---|---|---|")
    pairs = [(y, z) for y in (0, 1, 2) for z in (0, 1, 2)]
    res = {}
    procs = {}
    for (y, z) in pairs:
        nm = "r%s%s" % ("rbc"[y], "rbc"[z])
        fp = os.path.join(HERE, "logs", "probe2_%s.json" % nm)
        cmd = [sys.executable, os.path.join(HERE, "encode2.py"), "--m", "10",
               "--plain", "--drop", "r,%s,%s" % ("rbc"[y], "rbc"[z]),
               "--solver", "cadical195", "--out", fp]
        procs[nm] = (subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL), fp, time.time())
    for nm, (p, fp, t0) in procs.items():
        try:
            p.wait(timeout=300)
        except subprocess.TimeoutExpired:
            p.kill()
            res[nm] = ("TIMEOUT", 300.0)
            continue
        if os.path.exists(fp):
            with open(fp) as fh:
                d = json.load(fh)
            res[nm] = (d["status"], d["seconds"])
        else:
            res[nm] = ("ERROR", round(time.time() - t0, 1))
    any_sat = False
    for nm in sorted(res):
        st, sec = res[nm]
        out("| (%s,(%s,%s)) | 10 | %s | %.1f |"
            % (nm[0], nm[1], nm[2], st, sec))
        any_sat = any_sat or st == "SAT"
    out("")
    if not any_sat:
        out("No single-family drop is satisfiable at m = 10, so there is no "
            "model to check.  The task's purpose (the encoding *can* return "
            "SAT and models are checked) is met with the relaxation that does "
            "have models: **all nine needs families of the red edges dropped** "
            "(`--drop-colour r`).  That is a deviation from the literal test "
            "and is recorded as such.")
    out("")
    out("Relaxed instances (`--drop-colour r`, no normal form), one model per m:")
    out("")
    out("| m | status | seconds | vars | clauses | check2 (relaxed) | phase 1 "
        "(full) |")
    out("|---|---|---|---|---|---|---|")
    relaxed_needs = {RED: [], B1: check2.pairs_needed(B1),
                     B2: check2.pairs_needed(B2)}
    ms = list(range(8, 21))
    cases = [run_case(m, ["--plain", "--drop-colour", "r", "--matrix"],
                      tag="relax") for m in ms]
    models, ok2l = [], []
    for d in cases:
        m = d["m"]
        mat = d.get("matrix")
        if d["status"] != "SAT" or mat is None:
            out("| %d | %s | %s | %s | %s | - | - |"
                % (m, d["status"], d.get("seconds"), d.get("vars", ""),
                   d.get("clauses", "")))
            continue
        ok2, f2 = check2.check_matrix(mat, needs=relaxed_needs)
        full2, ff2 = check2.check_matrix(mat)
        models.append((m, mat))
        ok2l.append(ok2)
        out("| %d | SAT | %s | %s | %s | %s | %s |"
            % (m, d["seconds"], d["vars"], d["clauses"],
               "OK" if ok2 else "**FAIL** " + str(f2[:2]),
               "rejected; only red-needs failures: %s"
               % (bool(ff2) and all("colour r" in s for s in ff2))))
    # phase 1 checker on the same models: it must reject, and only for colour r
    if models:
        verdicts = phase1_verdicts([mat for (_m, mat) in models])
        agree = all((not v[0]) and all("colour r" in s for s in v[1])
                    for v in verdicts)
        out("")
        out("phase 1 checker on the %d models: %s"
            % (len(models), "all rejected, and every reported failure is a "
               "red-edge needs failure" if agree else "**UNEXPECTED**: %s" % verdicts))
        # sorted relabelling of a model is accepted by both checkers
        m0, mat0 = models[0]
        fr0 = list(range(min(10, m0)))
        p = sorted(range(m0), key=lambda v: tuple(mat0[v][f] for f in fr0))
        matp = permute(mat0, p)
        okp = check2.check_matrix(matp, needs=relaxed_needs)[0]
        vp = phase1_verdicts([matp])[0]
        out("sorted-free relabelling of the m=%d model: check2 relaxed %s, "
            "phase 1 %s (%s)" % (m0, okp, vp[0],
                                 "red needs only" if vp[0] is False else ""))
        log("test2: %d relaxed models, phase1 agreement=%s, check2 relaxed "
            "all ok=%s" % (len(models), agree, all(ok2l)))
        return agree and all(ok2l) and len(models) == len(ms)
    log("test2: no models found")
    return False


# -------------------------------------------------------------------- test 3
def test3():
    out("")
    out("## Test 3 -- the 1024-point representation in the normal form")
    out("")
    try:
        rep = rep_1024()
    except AssertionError as e:
        out("**FAILED to rebuild the 1024 representation from repo/**: %s" % e)
        return False
    p, edge, wit = relabel_to_normal_form(rep)
    rel = permute(rep, p)
    out("1024-point representation (rebuilt from `c15/phase1/repo/"
        "32_65-VICTORY.txt`):")
    out("")
    out("* red edge used: original points %d, %d (permutation prefix %s)"
        % (edge[0], edge[1], p[:10]))
    out("* witnesses (b,b),(b,c),(c,b),(c,c),(r,b),(b,r),(r,c),(c,r): %s" % wit)
    units = check2.normal_form_units()
    bad = []
    for (i, j, c) in units:
        if rel[i][j] != c:
            bad.append((i, j, c, rel[i][j]))
    out("* normal-form literals: %d, violated: %d" % (len(units), len(bad)))
    ok2, f2 = check2.check_matrix(rel)
    v1 = phase1_verdicts([rel])[0]
    out("* check2 accepts the relabelled matrix: %s" % ok2)
    out("* phase 1 checker accepts it: %s" % v1[0])
    if bad:
        out("")
        out("**VIOLATED LITERALS**: %s" % bad[:10])
    if not (ok2 and v1[0]):
        out("")
        out("**CHECKER DISAGREEMENT on the relabelled 1024-point matrix**: "
            "check2=%s %s, phase 1=%s" % (ok2, f2[:3], v1))
    log("test3: 39 units, %d violated, check2=%s phase1=%s"
        % (len(bad), ok2, v1[0]))
    return not bad and ok2 and v1[0]


# -------------------------------------------------------------------- test 4
def rowlex_bruteforce(ncase=400, seed=7):
    """Check the rowlex clause family really encodes row(u) <=lex row(v).

    Only m = 12 (frozen 0..9, free 10,11) is needed: the rowlex clauses of that
    instance mention only edges (u,f), (v,f) with f frozen, so a random
    assignment of those 20 edges plus the aux chain decides them exactly.
    """
    import random
    rnd = random.Random(seed)
    enc = PointCNF(12, normal_form=True, rowlex=True)
    fam = dict(enc.family_stats()).get("rowlex", 0)
    cl = [c for (n, cs) in enc.families if n == "rowlex" for c in cs]
    # the rowlex family only mentions edge variables and its own chain vars
    nedge_vars = 3 * (12 * 11 // 2)
    chain = sorted({abs(l) for c in cl for l in c if abs(l) > nedge_vars})
    mism = 0
    for _ in range(ncase):
        ru = [rnd.randrange(3) for _ in range(10)]
        rv = [rnd.randrange(3) for _ in range(10)]
        val = {}
        for f in range(10):
            for c in (0, 1, 2):
                val[enc.e(10, f, c)] = (ru[f] == c)
                val[enc.e(11, f, c)] = (rv[f] == c)
        # chain var t is true iff the rows agree on frozen positions 0..t
        for t, v in enumerate(chain):
            val[v] = (ru[:t + 1] == rv[:t + 1])
        sat = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cl)
        truth = (ru <= rv)          # python list lex order
        if sat != truth:
            mism += 1
    return fam, len(cl), ncase, mism


def run_many(specs, cap=CAP):
    """Run several (m, extra, solver, tag) cases in parallel children.

    A child that is still running at `cap` is killed; its row says TIMEOUT.
    """
    d = os.path.join(HERE, "_tmp_oracle")
    os.makedirs(d, exist_ok=True)
    procs = []
    for (m, extra, solver, tag) in specs:
        fp = os.path.join(d, "case_%s_%s_%d.json" % (tag, solver, m))
        if os.path.exists(fp):
            os.remove(fp)
        cmd = [sys.executable, os.path.join(HERE, "encode2.py"), "--m", str(m),
               "--solver", solver, "--out", fp] + extra
        p = subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        procs.append({"m": m, "extra": extra, "solver": solver, "p": p,
                      "fp": fp, "t0": time.time()})
    res = []
    for c in procs:
        left = cap - (time.time() - c["t0"])
        try:
            c["p"].wait(timeout=max(1.0, left))
            killed = False
        except subprocess.TimeoutExpired:
            c["p"].kill()
            c["p"].wait()
            killed = True
        dt = round(time.time() - c["t0"], 1)
        row = {"m": c["m"], "solver": c["solver"], "extra": " ".join(c["extra"]),
               "seconds": dt, "status": "TIMEOUT", "vars": "", "clauses": ""}
        if not killed and os.path.exists(c["fp"]):
            with open(c["fp"]) as fh:
                dd = json.load(fh)
            row.update({"status": dd["status"], "vars": dd["vars"],
                        "clauses": dd["clauses"], "seconds": dt})
        res.append(row)
    return res


def _phase1_wlog():
    p1 = {}
    try:
        with open(os.path.join(PHASE1, "results_T2.csv")) as fh:
            for row in fh:
                f = row.strip().split(",")
                if len(f) > 6 and f[1] == "wlog" and f[0].isdigit():
                    m = int(f[0])
                    if m not in p1 or f[3] == "UNSAT":
                        p1[m] = (f[3], f[4], f[5], f[6])
    except OSError:
        pass
    return p1


def test4():
    out("")
    out("## Test 4 -- normal-form runs at m = 23..34")
    out("")
    fam, ncl, ncase, mism = rowlex_bruteforce()
    out("Rowlex family for m = 12 (free points 10, 11): %d clauses; brute force "
        "over %d random row pairs (chain vars set by their defining "
        "equivalence): %d mismatches with row(u) <=lex row(v)%s"
        % (ncl, ncase, mism, "" if mism == 0 else " -> **ENCODING BUG**"))
    log("test4 rowlex bruteforce: %d clauses, %d cases, %d mismatches"
        % (ncl, ncase, mism))
    out("")
    p1 = _phase1_wlog()
    allok = mism == 0

    out("### With rowlex (T1 asks for CaDiCaL; Glucose 4.2 runs alongside)")
    out("")
    out("| m | solver | status | seconds | vars | clauses | phase 1 wlog "
        "status | phase 1 vars | agree |")
    out("|---|---|---|---|---|---|---|---|---|")
    rows = []
    for solver in ("cadical195", "glucose42"):
        # one wave per solver (12 children <= 14 cores), so the seconds are
        # honest wall-clock times and comparable with phase 1
        rows += run_many([(m, ["--normal-form"], solver, "nf")
                          for m in range(23, 35)])
    for d in sorted(rows, key=lambda r: (r["m"], r["solver"])):
        ref = p1.get(d["m"], ("-", "-", "-", "-"))
        agree = "-" if ref[0] == "-" else ("yes" if d["status"] == ref[0]
                                           else "**NO**")
        if ref[0] != "-" and d["status"] != ref[0]:
            allok = False
        if d["status"] not in ("UNSAT", "SAT"):
            allok = False
        out("| %d | %s | %s | %s | %s | %s | %s | %s | %s |"
            % (d["m"], d["solver"], d["status"], d["seconds"], d["vars"],
               d["clauses"], ref[0], ref[2], agree))
        log("test4 rowlex m=%d %s %s %ss vars=%s clauses=%s (phase1 %s)"
            % (d["m"], d["solver"], d["status"], d["seconds"], d["vars"],
               d["clauses"], ref[0]))

    out("")
    out("### Without rowlex, m = 23..28 (both solvers in parallel, 30 min cap)")
    out("")
    out("| m | solver | status | seconds | vars | clauses | phase 1 wlog "
        "(with rowlex) |")
    out("|---|---|---|---|---|---|---|")
    specs = []
    for m in range(23, 29):
        for solver in ("cadical195", "glucose42"):
            specs.append((m, ["--normal-form", "--no-rowlex"], solver, "norow"))
    rows = run_many(specs)
    for d in rows:
        ref = p1.get(d["m"], ("-", "-", "-", "-"))
        out("| %d | %s | %s | %s | %s | %s | %s |"
            % (d["m"], d["solver"], d["status"], d["seconds"], d["vars"],
               d["clauses"], ref[0]))
        log("test4 norow m=%d %s %s %ss vars=%s clauses=%s"
            % (d["m"], d["solver"], d["status"], d["seconds"], d["vars"],
               d["clauses"]))
    per_m = {}
    for d in rows:
        per_m.setdefault(d["m"], set()).add(d["status"])
    out("")
    out("Rows without rowlex: %s"
        % ", ".join("m=%d %s" % (m, "/".join(sorted(per_m[m])))
                    for m in sorted(per_m)))
    out("")
    out("A rowlex-free instance is a *weaker* formula (less symmetry breaking), "
        "so the run says nothing against the normal form either way; only the "
        "rowlex series carries the UNSAT comparison with phase 1.")
    return allok


def main():
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    for f in (RESULTS, LOG):
        if os.path.exists(f):
            open(f, "w").close()
    out("# C15 phase 2, T1 -- independent re-implementation: results")
    out("")
    out("Generated by `python test2.py` in `c15/phase2/` at %s."
        % time.strftime("%Y-%m-%d %H:%M:%S"))
    out("Python %s, numpy %s, python-sat %s."
        % (sys.version.split()[0], __import__("numpy").__version__,
           __import__("pysat").__version__))
    out("Phase 1 files: `c15/phase1/check.py` is used **only** as an external "
        "oracle (own process, black box); nothing in phase 2 imports it.")
    ok1 = test1()
    ok2 = test2()
    ok3 = test3()
    ok4 = test4()
    out("")
    out("## Summary")
    out("")
    out("| test | outcome |")
    out("|---|---|")
    out("| 1 check2 vs phase 1 (20000 random + 1024) | %s |"
        % ("PASS" if ok1 else "**FAIL**"))
    out("| 2 SAT sanity | %s |" % ("PASS" if ok2 else "**FAIL**"))
    out("| 3 1024 rep in normal form | %s |" % ("PASS" if ok3 else "**FAIL**"))
    out("| 4 normal-form runs agree with phase 1 | %s |"
        % ("PASS" if ok4 else "**FAIL**"))
    log("summary 1=%s 2=%s 3=%s 4=%s" % (ok1, ok2, ok3, ok4))
    return 0 if (ok1 and ok2 and ok3 and ok4) else 1


if __name__ == "__main__":
    sys.exit(main())
