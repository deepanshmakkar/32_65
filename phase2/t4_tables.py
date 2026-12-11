"""T4 -- build the REPORT tables from the result files (read-only).

Reads, and never writes, the authority files:
    results_T1.txt, results_T2.csv, results_T3.csv        (phase 2)
    ../phase1/results_T2.csv, ../phase1/results_T3.csv     (phase 1)
    ../phase1/results_T2_drat.txt                          (phase 1 DRAT table)

Prints markdown tables + the derived group coverage to stdout.
Usage (from c15/phase2/):  python t4_tables.py > results_T4_tables.md
"""
import csv
import os
import re
from math import gcd

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = os.path.join(os.path.dirname(HERE), "phase1")


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def moduli(name):
    try:
        return [int(x) for x in name.split("x")]
    except ValueError:
        return []


def order(name):
    n = 1
    for m in moduli(name):
        n *= m
    return n


def is_cyclic(name):
    ms = moduli(name)
    return all(gcd(a, b) == 1 for i, a in enumerate(ms) for b in ms[i + 1:])


def abelian_types(n):
    """All abelian group types of order n, as tuples of prime-power moduli."""
    def factor(x):
        f, d = {}, 2
        while d * d <= x:
            while x % d == 0:
                f[d] = f.get(d, 0) + 1
                x //= d
            d += 1
        if x > 1:
            f[x] = f.get(x, 0) + 1
        return f

    def partitions(k):
        if k == 0:
            return [()]
        out = []
        for first in range(k, 0, -1):
            for rest in partitions(k - first):
                if not rest or rest[0] <= first:
                    out.append((first,) + rest)
        return out

    types = [()]
    for p, e in sorted(factor(n).items()):
        new = []
        for t in types:
            for part in partitions(e):
                new.append(t + tuple(p ** a for a in part))
        types = new
    return sorted(types)


def name_of(t):
    ms = sorted(t, reverse=True)
    return "x".join(str(m) for m in ms)


def main():
    # ---------------- point runs, phase 2 (T1 + T2)
    t2 = rows(os.path.join(HERE, "results_T2.csv"))
    p1t2 = rows(os.path.join(P1, "results_T2.csv"))
    print("## Phase 1 point runs (`../phase1/results_T2.csv`)\n")
    wl = [r for r in p1t2 if r["variant"] == "wlog" and r["status"] == "UNSAT"]
    print("| m | variant | solver | seconds | vars | clauses |")
    print("|---|---|---|---|---|---|")
    best = {}
    for r in p1t2:
        if r["status"] != "UNSAT":
            continue
        m = int(r["m"])
        s = float(r["seconds"])
        if m not in best or s < float(best[m]["seconds"]):
            best[m] = r
    for m in sorted(best):
        r = best[m]
        print("| %d | %s | %s | %.1f | %s | %s |"
              % (m, r["variant"], r["solver"], float(r["seconds"]),
                 r["vars"], r["clauses"]))
    print("\nUNSAT sizes (phase 1, fastest run per size): %s\n"
          % ", ".join(str(m) for m in sorted(best)))

    # ---------------- phase 2 point runs
    print("## Phase 2 point runs (`results_T2.csv`)\n")
    print("| m | solver | status | seconds | proof bytes | drat |")
    print("|---|---|---|---|---|---|")
    for r in t2:
        print("| %s | %s | %s | %s | %s | %s |"
              % (r["m"], r["solver"], r["status"], r["seconds"],
                 r["proof_bytes"] or "-", r["drat_verdict"] or "-"))
    print()

    # ---------------- DRAT: phase 1 verified sizes
    drat = os.path.join(P1, "results_T2_drat.txt")
    sizes = set()
    if os.path.exists(drat):
        txt = open(drat).read()
        for line in txt.splitlines():
            if "VERIFIED" in line and not line.strip().startswith("#"):
                nums = re.findall(r"\b(\d+)\b", line)
                if nums:
                    sizes.add(int(nums[0]))
    print("## DRAT\n")
    print("phase-1 sizes with a VERIFIED drat-trim replay: %s"
          % ", ".join(str(s) for s in sorted(sizes)))
    print()
    # T4 re-ran the two phase-2 proofs alone; verdicts in results_T4_drat.txt
    t4 = os.path.join(HERE, "results_T4_drat.txt")
    if os.path.exists(t4):
        print("T4 re-runs of the phase-2 proofs (`results_T4_drat.txt`):\n")
        print("| m | verdict | time |")
        print("|---|---|---|")
        for line in open(t4):
            m = re.match(r"VERDICT m = (\d+): (\w+) \(([\d.]+) s\)", line)
            if m:
                print("| %s | %s | %s s |" % (m.group(1), m.group(2),
                                               m.group(3)))
        print()

    # ---------------- groups: union of the two CSVs
    g1 = rows(os.path.join(P1, "results_T3.csv"))
    g2 = rows(os.path.join(HERE, "results_T3.csv"))
    status = {}
    for r in g1 + g2:
        key = tuple(sorted(moduli(r["group"]), reverse=True))
        if not key:
            continue
        if r["status"] == "UNSAT":
            status[key] = "UNSAT"
        elif status.get(key) != "UNSAT":
            status[key] = r["status"]
    print("## Group coverage (union of phase 1 and phase 2 `results_T3.csv`)\n")
    print("| order | abelian groups | UNSAT | not settled |")
    print("|---|---|---|---|")
    full, gaps = [], []
    for n in range(24, 73):
        types = abelian_types(n)
        un = sum(1 for t in types
                 if status.get(tuple(sorted(t, reverse=True))) == "UNSAT")
        miss = [name_of(t) for t in types
                if status.get(tuple(sorted(t, reverse=True))) != "UNSAT"]
        print("| %d | %d | %d | %s |"
              % (n, len(types), un, ", ".join(miss) if miss else "-"))
        if not miss:
            full.append(n)
        else:
            gaps.append((n, miss))
    print("\norders with every abelian group UNSAT: %s" % ", ".join(map(str, full)))
    print("\norders with a gap: %s"
          % ("; ".join("%d: %s" % (n, ", ".join(m)) for n, m in gaps) or "none"))
    print("\nremaining 2-groups: 2x2x2x2x2x2 (order 64)\n")

    # a cyclic group Z/n is named in the CSVs by its prime-power moduli, e.g.
    # Z/74 as "37x2", Z/72 as "9x8"; canonical key = those moduli, descending.
    def cyc_key(n):
        types = [t for t in abelian_types(n) if is_cyclic(name_of(t))]
        assert len(types) == 1, (n, types)
        return tuple(sorted(types[0], reverse=True))

    cyc_order = {}
    for r in g1 + g2:
        if not is_cyclic(r["group"]):
            continue
        n = order(r["group"])
        if r["status"] == "UNSAT":
            cyc_order[n] = "UNSAT"
        elif cyc_order.get(n) != "UNSAT":
            cyc_order[n] = r["status"]

    def cyc_status(n):
        s1, s2 = status.get(cyc_key(n)), cyc_order.get(n)
        if "UNSAT" in (s1, s2):
            return "UNSAT"
        return s1 or s2
    cyc = {n: cyc_status(n) for n in range(24, 151)}
    ok = sorted(n for n, s in cyc.items() if s == "UNSAT")
    bad = [n for n in range(min(ok), max(ok) + 1) if n not in ok] if ok else []
    print("cyclic Z/n UNSAT: n = %d..%d (%d values), holes inside: %s"
          % (min(ok), max(ok), len(ok), ", ".join(map(str, bad)) or "none"))
    timed = sorted(n for n, s in cyc.items() if s not in (None, "UNSAT"))
    print("cyclic Z/n NOT settled: %s" % (timed or "none"))


if __name__ == "__main__":
    main()
