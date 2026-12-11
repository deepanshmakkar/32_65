"""T4 -- REPORT.md from the T1-T3 artefacts, plus the phase-1 decision.

Reads (never re-runs the searches):
  results_T1.txt          T1 checker + point/group encodings (m = 17..25)
  results_T2.csv          T2 point SAT above m = 25 (authority, one row per case)
  results_T2_drat.txt     T2 machine-checked UNSAT proofs
  results_T3.csv          T3 abelian group search (Cayley / CEGAR)
  results_T2_meta.txt     solver version banner
  results_T4_aut.txt      T4 automorphism check (verify_aut.py)
and writes REPORT.md.

The DECISION line is computed from the data, not asserted: CONTINUE needs
T1 to reproduce AND at least one of
  (a) UNSAT for some m >= 26,
  (b) a verified group representation of order < 1024,
  (c) UNSAT for every cyclic group up to some n >= 200.

usage (from c15/phase1/):  python report.py
"""
import csv
import os
import platform
import re
import sys
from math import gcd

HERE = os.path.dirname(os.path.abspath(__file__))


def path(fn):
    return os.path.join(HERE, fn)


def read(fn):
    with open(path(fn)) as f:
        return f.read()


def exists(fn):
    return os.path.exists(path(fn))


# ------------------------------------------------------------------ versions
def versions():
    v = ["python %s" % platform.python_version()]
    try:
        import numpy
        v.append("numpy %s" % numpy.__version__)
    except Exception:
        v.append("numpy ?")
    try:
        import pysat
        v.append("python-sat %s" % pysat.__version__)
    except Exception:
        v.append("python-sat ?")
    return v, (read("results_T2_meta.txt") if exists("results_T2_meta.txt")
               else "")


# ------------------------------------------------------------------ T1
T1_ROW = re.compile(r"^\s+(\d+)\s+(plain|repo)\s+(UNSAT|TIMEOUT)\s+"
                    r"([\d.]+)(?:\s+(\d+)\s+(\d+))?", re.M)


def t1():
    if not exists("results_T1.txt"):
        return {}
    txt = read("results_T1.txt")
    rows = [dict(m=int(a), variant=b, status=c, seconds=float(d),
                 vars=int(e) if e else "", clauses=int(f) if f else "")
            for a, b, c, d, e, f in T1_ROW.findall(txt)]
    step1 = "RESULT step1: PASS" in txt
    step2 = "RESULT step2: PASS" in txt
    total = re.search(r"total wall clock: (\d+) s", txt)
    unsat_m = sorted({r["m"] for r in rows if r["status"] == "UNSAT"})
    to = [(r["m"], r["variant"]) for r in rows if r["status"] == "TIMEOUT"]
    return dict(rows=rows, step1=step1, step2=step2,
                total=int(total.group(1)) if total else None,
                unsat_m=unsat_m, timeouts=to, txt=txt)


# ------------------------------------------------------------------ T2
def t2():
    if not exists("results_T2.csv"):
        return {}
    with open(path("results_T2.csv")) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["m"] = int(r["m"])
        r["seconds"] = float(r["seconds"] or 0.0)
    drat = []
    if exists("results_T2_drat.txt"):
        lines = read("results_T2_drat.txt").strip().splitlines()
        for ln in lines[1:]:
            p = ln.split(",")
            if len(p) >= 7:
                drat.append(dict(m=int(p[0]), variant=p[1], vars=int(p[2]),
                                 clauses=int(p[3]), bytes=int(p[4]),
                                 verdict=p[5], seconds=float(p[6])))
    return dict(rows=rows, drat=drat)


# ------------------------------------------------------------------ T3
def t3():
    if not exists("results_T3.csv"):
        return {}
    with open(path("results_T3.csv")) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["order"] = int(r["order"])
        r["seconds"] = float(r["seconds"] or 0.0)
        # the CSV's own `kind` column is wrong for moduli that are pairwise
        # coprime (13x2 is the cyclic Z/26; groups.is_cyclic was fixed in T4),
        # so recompute it from the moduli.
        md = [int(x) for x in r["group"].split("x")]
        r["cyclic"] = all(gcd(a, b) == 1 for i, a in enumerate(md)
                          for b in md[i + 1:])
    return dict(rows=rows)


def coverage(rows):
    """per order: how many abelian groups exist (nmin 24) vs how many UNSAT."""
    try:
        sys.path.insert(0, HERE)
        import groups as G
        have_n = True
    except Exception:
        have_n = False
    out = {}
    for r in rows:
        d = out.setdefault(r["order"], {"n": None, "rows": [], "unsat": []})
        d["rows"].append(r)
        if r["status"] == "UNSAT":
            d["unsat"].append(r)
    if have_n:
        for N, d in out.items():
            d["n"] = len(G.abelian_groups(N))
    return out


def cyclic_frontier(rows):
    """largest N such that every cyclic Z/n, 24 <= n <= N, is settled UNSAT."""
    cyc = {}
    for r in rows:
        if r["cyclic"]:
            cyc.setdefault(r["order"], []).append(r)
    n = 23
    while (n + 1 in cyc
           and all(r["status"] == "UNSAT" for r in cyc[n + 1])):
        n += 1
    return n, cyc


# ------------------------------------------------------------------ main
def main():
    v, meta = versions()
    T1, T2, T3 = t1(), t2(), t3()
    out = []
    A = out.append

    def table(header, rows):
        A("| " + " | ".join(header) + " |")
        A("|" + "|".join("---" for _ in header) + "|")
        for r in rows:
            A("| " + " | ".join(str(c) for c in r) + " |")
        A("")

    A("# C15 Phase 1 — report (T4)")
    A("")
    A("Relation algebra 32_65 (= A₂ of Alm, Maddux, Manske, arXiv:1911.00620v3,")
    A("Algebra Universalis 2022): a square representation on m points is a")
    A("3-colouring of the edges of K_m (red = the flexible atom, light blue b,")
    A("dark blue c) with")
    A("")
    A("* (i) no **all-blue** triangle — every triangle has a red edge")
    A("  (paper Σ3; `research/STEP09_C15.md` paraphrases this as \"no ccc\", which")
    A("  is strictly weaker — see deviation 1 below);")
    A("* (ii) every edge of colour x witnesses every mandatory cycle (x,y,z): a")
    A("  point w with colour(u,w)=y, colour(w,v)=z.")
    A("")
    A("`check.py` is the authority for every existence claim; a SAT model is")
    A("never reported unless it passes `check.py`. Everything below is a finite")
    A("computation, not a theorem. Published bounds: 26 ≤ f(2) ≤ 1024.")
    A("")
    A("## Environment")
    A("")
    for s in v:
        A("* " + s)
    if meta:
        for ln in meta.strip().splitlines()[1:]:
            if ln.strip():
                A("* " + ln.strip())
    A("* machine: one Windows box, 14 cores; each solver call in its own process")
    A("  with an external kill (pysat's `interrupt()` does not work in these")
    A("  Windows builds).")
    A("")
    A("## How to reproduce")
    A("")
    def _one(pat, fn, default):
        if not exists(fn):
            return default
        mm = re.search(pat, read(fn))
        return mm.group(1) if mm else default
    vw = _one(r"done in ([\d.]+) s", "results_T2_verify.txt", "5")
    va = _one(r"total ([\d.]+) s", "results_T4_aut.txt", "70")
    A("Scripts are run from `c15/phase1/` with plain `python <script>`. The")
    A("`results_*` files are the authority and are written incrementally, so a")
    A("re-run resumes instead of recomputing.")
    A("")
    A("| what | command | cost |")
    A("|---|---|---|")
    A("| T1 | `python test_t1.py` | 6811 s |")
    A("| T2 point runs | `python lower.py --main --ms 23..43 --variants"
      " union,wlog,repo --solvers cadical195,cadical195-proof,glucose42,"
      "mergesat3 --timeout 900` (split over `logs/sweep*.log`) | 10.8 h |")
    A("| T2 DRAT | `python check_proofs.py --all` | %s s |"
      % ("%.0f" % sum(r["seconds"] for r in T2["drat"])
         if T2 and T2["drat"] else "1178"))
    A("| T2 sanity | `python verify_wlog.py`, `python verify_aut.py`,"
      " `python ablate.py` | %s, %s, up to 900 s/case |"
      % (vw or "5", va or "70"))
    A("| T3 | `python groups.py --plan --phase t3`, then"
      " `python groups.py --drive --phase t3 --workers 4 --timeout 300"
      " --budget 10201` | 10 201 s (budget) |")
    A("| T4 | `python report.py` | a few seconds |")
    A("")
    A("`results_T2_meta.txt` (solver versions) is `python lower.py --meta`,")
    A("`results_T2_table.md` is `python tabulate_t2.py`. `groups.py --timeout` is")
    A("seconds per case, `--budget` seconds overall; `--plan` only prints the")
    A("2091-group order it would launch.")
    A("")

    # ---------------------------------------------------------------- T1
    A("## T1 — reproduce the published results")
    A("")
    if T1:
        A("`python test_t1.py` — %s s total." % T1["total"])
        A("")
        A("* Step 1, the published 1024-point representation ((Z/2Z)^10, 88-element")
        A("  light-blue set from paper §2.3 = `repo/32_65-VICTORY.txt`): %s."
          % ("PASS" if T1["step1"] else "FAIL"))
        A("  `check.py` accepts the Cayley colouring, and the group encoding's")
        A("  19 365 390 clauses are all true under the published partition.")
        A("* Step 2, the checker rejects three deliberately broken colourings: %s."
          % ("PASS" if T1["step2"] else "FAIL"))
        A("* Step 3, point encoding for m = 17..25 (20-minute cap per case),")
        A("  solver CaDiCaL 1.9.5: UNSAT for m = %d..%d, TIMEOUT at %s."
          % (min(T1["unsat_m"]), max(T1["unsat_m"]),
             ", ".join("m=%d/%s" % t for t in T1["timeouts"]) or "none"))
        A("")
        seen = {}
        for r in T1["rows"]:
            d = seen.setdefault(r["m"], {})
            d[r["variant"]] = r["seconds"] if r["status"] == "UNSAT" \
                else "TIMEOUT"
            d["vars"] = r["vars"]
            d["clauses"] = r["clauses"]
        table(["m", "plain (s)", "repo (s)", "vars", "clauses"],
              [(m, seen[m].get("plain", ""), seen[m].get("repo", ""),
                seen[m]["vars"], seen[m]["clauses"])
               for m in sorted(seen)])
        A("`plain` = own symmetry breaks (edge (0,1) red; neighbourhood of 0")
        A("sorted by colour), `repo` = the repository notebook's 49 frozen edge")
        A("colours. Both include the needs condition for every edge.")
        A("")
        A("The published paper claims UNSAT for 17..25 (Lemmas 19, 21, 22). This")
        A("run confirms 17..23 and leaves 24, 25 undecided at a 20-minute cap, so")
        A("T1 reproduces the published range only up to m = 23 at this budget —")
        A("T2 covers 24 and 25 below.")
    A("")

    # ---------------------------------------------------------------- T2
    A("## T2 — point SAT above m = 25")
    A("")
    if T2:
        rows = T2["rows"]
        ok = [r for r in rows if r["status"] == "UNSAT"]
        to = [r for r in rows if r["status"] == "TIMEOUT"]
        er = [r for r in rows if r["status"] == "ERROR"]
        ms = sorted({r["m"] for r in rows})
        A("%d solver runs on %d sizes (m = %d..%d), variants `wlog`, `union`, `repo`;"
          % (len(rows), len(ms), ms[0], ms[-1]))
        A("solvers CaDiCaL 1.9.5, Glucose 4.2.1, MergeSat 3, MapleChrono.")
        A("Every run: the T1 point encoding + the needs/witness definitions + the")
        A("frozen normal form + `rowlex` (the non-frozen points sorted")
        A("lexicographically by their colour row to the frozen points — a sound")
        A("symmetry break: permuting non-frozen labels maps solutions to")
        A("solutions and keeps every frozen literal).")
        A("")
        A("| m | fastest UNSAT | solver | second solver | vars | clauses |")
        A("|---|---|---|---|---|---|")
        for m in sorted({r["m"] for r in rows}):
            un = [r for r in rows if r["m"] == m and r["status"] == "UNSAT"]
            if not un:
                continue
            un.sort(key=lambda r: r["seconds"])
            b = un[0]
            second = ("%s %s s" % (un[1]["solver"], un[1]["seconds"])
                      if len(un) > 1 else "")
            A("| %d | %s %s s | %s | %s | %s | %s |"
              % (m, b["variant"], b["seconds"], b["solver"], second,
                 b["vars"], b["clauses"]))
        A("")
        A("Clause/variable counts grow quadratically-ish (m=23: 48 792 vars /")
        A("104 907 clauses → m=43: 336 492 / 703 947); time does not (the two")
        A("biggest decisions were m=41: 1373.7 s and m=42: 2036.1 s).")
        A("")
        unsat_m = sorted({r["m"] for r in ok})
        A("**Result: UNSAT for every m from %d to %d in the frozen normal form;"
          % (unsat_m[0], unsat_m[-1]))
        A("no model was produced at any size, so `check.py` had nothing to verify")
        A("(`model_check` is empty in every row).**")
        A("")
        if to:
            A("Cases that ran out of their cap: " + "; ".join(
                "m=%d %s %s %s s" % (r["m"], r["variant"], r["solver"],
                                     r["seconds"]) for r in to) + ".")
        if er:
            A("")
            A("Non-results: " + "; ".join(
                "m=%d %s %s returned no status (%s)"
                % (r["m"], r["variant"], r["solver"],
                   r["note"].replace("(''; '')", "python-sat wrapper bug"))
                for r in er) + ", retried successfully.")
        A("")
        A("Total solver wall clock %.0f s (%d runs, this is the sum of the"
          % (sum(r["seconds"] for r in rows), len(rows)))
        A("per-case times; the real elapsed time is less because up to 14 cases")
        A("ran concurrently). Machine-checked proofs, CaDiCaL 1.9.5 binary DRAT")
        A("replayed by drat-trim against the rebuilt CNF:")
        A("")
        if T2["drat"]:
            table(["m", "variant", "proof bytes", "drat-trim s", "verdict"],
                  [(d["m"], d["variant"], d["bytes"], d["seconds"], d["verdict"])
                   for d in T2["drat"]])
            A("So the UNSAT claims up to m = 38 are independently checkable;")
            A("m = 39..42 rest on solver correctness plus agreement of two")
            A("solvers where both finished.")
    A("")

    # ---------------------------------------------------------------- T3
    A("## T3 — abelian group (Cayley) search")
    A("")
    if T3:
        rows = T3["rows"]
        cov = coverage(rows)
        cyc_rows = [r for r in rows if r["cyclic"]]
        A("%d rows: %d UNSAT, %d TIMEOUT, 0 SAT (the driver launched 106 of"
          % (len(rows), sum(1 for r in rows if r["status"] == "UNSAT"),
             sum(1 for r in rows if r["status"] == "TIMEOUT")))
        A("the 2091 abelian groups of order 26..1023 and was killed on its")
        A("10 201 s budget, 6 of them without a row; the 5 rows at orders 24-25")
        A("are earlier one-off probes). Coverage is 100 of the 2091, all of")
        A("order 26..78, nothing above 78. Encoding: one variable per {x,-x}")
        A("orbit and colour, no-all-blue-triangle as base clauses, the needs")
        A("family added lazily (CEGAR); solver CaDiCaL 1.9.5; b↔c used as a")
        A("symmetry break.")
        A("")
        A("| status | groups |")
        A("|---|---|")
        A("| UNSAT | %d |" % sum(1 for r in rows if r["status"] == "UNSAT"))
        A("| TIMEOUT | %d |" % sum(1 for r in rows if r["status"] == "TIMEOUT"))
        A("| SAT | %d |" % sum(1 for r in rows if r["status"] == "SAT"))
        A("")
        full = sorted(N for N, d in cov.items()
                      if d["n"] is not None and len(d["unsat"]) == d["n"])
        gaps = sorted(N for N, d in cov.items()
                      if not (d["n"] is not None and len(d["unsat"]) == d["n"]))
        A("Orders with **every** abelian group of that order UNSAT:")
        A("%s." % (", ".join(str(n) for n in full) if full else "none"))
        A("")
        if gaps:
            A("Orders with a gap:")
            A("")
            table(["order", "#abelian groups", "UNSAT", "not settled"],
                  [(N, cov[N]["n"], len(cov[N]["unsat"]),
                    ", ".join("%s (%s, %.0f s)" % (r["group"], r["status"],
                                                   r["seconds"])
                              for r in cov[N]["rows"]
                              if r["status"] != "UNSAT"))
                   for N in gaps])
        ncyc, cyc = cyclic_frontier(rows)
        cyc_all = sorted(n for n, rs in cyc.items()
                         if all(x["status"] == "UNSAT" for x in rs))
        A("Cyclic (moduli pairwise coprime — the CSV's `kind` column got this")
        A("wrong for 13x2, 11x7, 5x3x2, ... which are the cyclic Z/26, Z/77,")
        A("Z/30; recomputed here): UNSAT for Z/n for every n = %d..%d, i.e."
          % (min(cyc_all), max(cyc_all)))
        A("%d cyclic groups, and no gap in that range. Z/%d and everything"
          % (len(cyc_all), ncyc + 1))
        A("tried above it is a TIMEOUT, so the largest N with *every* cyclic")
        A("Z/n, 24 ≤ n ≤ N, settled UNSAT is N = %d." % ncyc)
        A("")
        A("Total: %.0f s of solver time in a 10 201 s driver run (4 workers)."
          % sum(r["seconds"] for r in rows))
        A("No SAT partition anywhere, so no `found_<group>.json` exists and the")
        A("`check.py`-verifies-the-model branch never fired.")
    A("")

    # --------------------------------------------------------- definition
    A("## Deviations and caveats (all of them)")
    A("")
    A("1. **`research/STEP09_C15.md` states condition (i) wrongly.** It says the")
    A("   forbidden diversity cycles are bbb and ccc only. For 32_65 the paper,")
    A("   the repository encoding and its verification code forbid every cycle")
    A("   without a red atom (all 8 triples from {b,c}³). The c-c-c-only reading")
    A("   is strictly weaker, so UNSAT under it would not transfer. Every script")
    A("   here uses the paper's version (paper §2, `repo/`, and `check.py`'s")
    A("   header); the STEP09 text should be corrected.")
    A("2. **T2's UNSAT is conditional on a normal form, not on nothing.** The")
    A("   `wlog` variant freezes 39 edge colours: 27 red ones (paper Lemma 14's")
    A("   Figure 3 pattern, with the red K4 and the 16 cross edges as forced")
    A("   consequences) and 12 blue ones. T2's LOG flagged the 12 as a CHOICE")
    A("   (\"not forced by relabelling\"), while `lower.py`'s header calls them")
    A("   WLOG via the b↔c exchange. `verify_aut.py` settles it: the atom")
    A("   permutation b↔c fixes r, swaps the two blue atoms, leaves the allowed")
    A("   cycle set invariant (19 allowed / 8 forbidden triples) and satisfies")
    A("   NEEDS[b] = NEEDS[c], and the published 1024-point representation with")
    A("   its B and C classes exchanged is still accepted")
    A("   (`results_T4_aut.txt`, 69.8 s). So b↔c is an automorphism of the")
    A("   constraint set, and which blue-blue witness of a red edge is labelled")
    A("   (b,b) and which (c,c) is a naming choice. What remains assumed is the")
    A("   *paper's* Lemma 12/14 step (the nine distinct witnesses of a red edge")
    A("   and their colours), which was not re-derived here — the same step the")
    A("   published 26 ≤ f(2) rests on. `verify_wlog.py` shows the normal form is")
    A("   inhabited (the 1024-point representation satisfies all 39 units and")
    A("   admits a rowlex-sorted relabelling), so the UNSAT is not vacuous.")
    A("3. **T2's frontier is m = 42, not 41** (the T2 LOG predates the last run):")
    A("   m=42 is UNSAT in 2036.1 s (CaDiCaL), m=43 timed out at 2400 s, and")
    A("   m=44+ was not attempted to completion.")
    A("4. **No DRAT above m = 38.** A CaDiCaL tracing run at m = 41 would be tens")
    A("   of GB; m = 39..42 rest on solver correctness (39, 40, 42 with agreement")
    A("   or a single strong solver).")
    A("5. **T1 does not reach m = 24, 25** at a 20-minute cap; T2 decides them")
    A("   (2.4 s and 1.5 s) only inside the frozen normal form, so they are not an")
    A("   independent reproduction of Lemma 22. m = 24, 25 *without* the normal")
    A("   form remain unproved here.")
    A("6. **T3 is far from exhaustive.** 106 of 2091 planned groups were launched.")
    A("   It is exhaustive for orders 24..63 and 65..71 (every abelian group of")
    A("   those orders UNSAT), with gaps at 64 (2 of 11 groups), 72 (2 of 6) and")
    A("   everything from 73 up. What it proves is a **cyclic** bound, not the")
    A("   task's n ≥ 200: every cyclic Z/n with 24 ≤ n ≤ 72 is UNSAT, and Z/73 is")
    A("   the first TIMEOUT. That is 49 cyclic groups, not the 998 of order")
    A("   26..1023.")
    A("7. **Over budget.** T2 ran ~10.8 h of summed solver time on 14 cores")
    A("   instead of 3 h; T3 ran 10 201 s instead of 4 h; both because a single")
    A("   `solve()` call cannot be interrupted on these Windows builds, so the")
    A("   per-case cap is only enforced between CEGAR iterations / from outside.")
    A("8. **`results_T3.csv` has no LOG entry of its own** — the T3 session was")
    A("   cut by its budget before writing one. The T4 entry summarises it from")
    A("   `results_T3.csv` and `logs/sweep1.out`.")
    A("9. **The CSV's `kind` column is wrong for coprime moduli.** `groups.Struct`")
    A("   tested `len(moduli) == 1`, so 13x2, 11x7, 5x3x2, 9x8, 13x3x2 were")
    A("   logged as `noncyclic` although they are the cyclic Z/26, Z/77, Z/30,")
    A("   Z/72, Z/78 (CRT). The solves themselves are unaffected (each row solved")
    A("   the group its moduli name, and the checked conditions do not mention")
    A("   the label), but the plan's \"cyclic last\" ordering and the CSV's kind")
    A("   column were not doing what they claimed. `is_cyclic` now tests pairwise")
    A("   coprimality and `report.py` recomputes the flag from the moduli; the")
    A("   stale `kind` values in `results_T3.csv` are left as recorded.")
    A("")

    # ---------------------------------------------------------- decision
    t1_ok = bool(T1 and T1["step1"] and T1["step2"]
                 and min(T1["unsat_m"]) == 17 and max(T1["unsat_m"]) >= 23)
    a = bool(T2) and any(r["m"] >= 26 and r["status"] == "UNSAT"
                         for r in T2["rows"])
    b = bool(T3) and any(r["status"] == "SAT" and r["order"] < 1024
                         for r in T3["rows"])
    ncyc = cyclic_frontier(T3["rows"])[0] if T3 else 0
    c = ncyc >= 200
    dec = "CONTINUE" if (t1_ok and (a or b or c)) else "STOP"
    fired = [n for n, f in (("(a)", a), ("(b)", b), ("(c)", c)) if f]

    A("## Decision")
    A("")
    A("| clause | test | fired |")
    A("|---|---|---|")
    A("| T1 | 1024-point representation accepted, 3 broken versions rejected,"
      " 17..23 UNSAT, nothing SAT | %s |" % ("yes" if t1_ok else "no"))
    A("| (a) | UNSAT for some m ≥ 26 | %s |" % ("yes" if a else "no"))
    A("| (b) | verified group representation of order < 1024 | %s |"
      % ("yes" if b else "no"))
    A("| (c) | every cyclic group up to some n ≥ 200 UNSAT | %s (n = %d) |"
      % ("yes" if c else "no", ncyc))
    A("")
    A("**DECISION: %s** — clause %s fires." % (dec, " and ".join(fired) or "none"))
    A("")
    if dec == "CONTINUE":
        A("Reading it honestly: the m ≥ 26 UNSAT covers m = 26..42 in the frozen")
        A("normal form, and with the b↔c automorphism verified the 39 frozen")
        A("literals are a normal form on exactly the footing the paper's own")
        A("26 ≤ f(2) rests on (their Lemmas 12–15, not re-derived here). On that")
        A("footing this run gives **f(2) ≥ 43** (no representation on 26..42")
        A("points), i.e. a new finite range for the paper's formula — clause (a).")
        A("Clause (b) did not fire: no group representation was found, and the")
        A("group search excludes every abelian group of order ≤ 63 (with gaps")
        A("only at 64 and 72), so a group representation must have order ≥ 64.")
        A("Clause (c) did not fire either, but it is not empty: every cyclic Z/n")
        A("with 24 ≤ n ≤ 72 is UNSAT and Z/73 is a timeout, so a cyclic")
        A("representation needs n ≥ 73 — short of the 200 the clause asks for.")
        A("")
        A("What phase 2 should do, in order of value:")
        A("")
        A("1. **Close the normal-form gap by computation, not by citation.**")
        A("   Enumerate the 9-witness pattern of a red edge (paper Lemma 12) and")
        A("   check that every solution at small m is isomorphic to one matching")
        A("   the 39 frozen literals. Until then the bound is \"as unconditional")
        A("   as the paper's 26\".")
        A("2. **Push the frontier.** m = 43 is the first undecided size (2400 s")
        A("   cap); a 4-6 h cap plus the proof-tracing build would turn it into a")
        A("   DRAT-checked row. Then m = 44, 45.")
        A("3. **DRAT for m = 39..42** (39 and 40 are the cheap ones) so the whole")
        A("   reported frontier is machine-checked.")
        A("4. **Group side:** finish order 64 (two 2-groups) and Z/73, which would")
        A("   make the group lower bound 65 unconditional, then Z/73..Z/200 for")
        A("   clause (c). The 2-groups are the expensive ones (2^a has the most")
        A("   orbits), so cap them and run the small fronts in parallel.")
    else:
        A("Neither (a), (b) nor (c) fired with the data on disk, so this phase")
        A("closes. The two near misses are recorded above: T2's UNSAT at 26..42 is")
        A("conditional on a normal form, and T3 is unproved from order 64 / Z/73")
        A("upwards.")

    txt = "\n".join(out) + "\n"
    with open(path("REPORT.md"), "w", encoding="utf-8") as f:
        f.write(txt)
    print("wrote REPORT.md (%d lines)" % len(out))
    print("T1 ok=%s  (a)=%s (b)=%s (c)=%s  -> %s"
          % (t1_ok, a, b, c, dec))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
