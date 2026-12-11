"""Summarise results_T2.csv: fastest UNSAT and slowest case per (m, variant)."""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "results_T2.csv")


def main(argv):
    rows = []
    with open(CSV, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                r["seconds"] = float(r["seconds"] or 0)
            except ValueError:
                r["seconds"] = 0.0
            rows.append(r)
    best = {}
    for r in rows:
        if r["status"] != "UNSAT":
            continue
        k = (int(r["m"]), r["variant"])
        b = best.get(k)
        if b is None or r["seconds"] < b["seconds"]:
            best[k] = r
    out = []
    out.append("| m | variant | fastest UNSAT | second solver | clauses | vars |")
    out.append("|---|---|---|---|---|---|")
    for m in sorted({k[0] for k in best}):
        for variant in ("wlog", "union", "repo"):
            b = best.get((m, variant))
            if not b:
                continue
            same = [r for r in rows if r["status"] == "UNSAT"
                    and int(r["m"]) == m and r["variant"] == variant
                    and r["solver"] != b["solver"]]
            same.sort(key=lambda r: r["seconds"])
            second = ("%s %.1f s" % (same[0]["solver"], same[0]["seconds"])
                      if same else "")
            out.append("| %d | %s | %s %.1f s | %s | %s | %s |"
                       % (m, variant, b["solver"], b["seconds"], second,
                          b["clauses"], b["vars"]))
    text = "\n".join(out)
    print(text)
    path = os.path.join(HERE, "results_T2_table.md")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text + "\n")
    if "--quiet" not in argv:
        print("\nwrote", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
