"""T2 -- frontier (m = 43, 44, 45) and DRAT certificates (m = 39..42).

Every solver call is a separate `encode2.py` child process, killed from outside
at its cap (pysat's interrupt does not work on this Windows machine -- phase 1
finding).  `results_T2.csv` is rewritten after every completed case, so a crash
loses only the cases still running.

Usage (from c15/phase2/):
    python t2.py --frontier      # m = 43,44,45 x CaDiCaL,Glucose, 4 h cap each
    python t2.py --certs         # m = 39,40 then 41,42, CaDiCaL + binary DRAT
    python t2.py --all           # both, sharing one process pool (default)

Disk rule (STEP10): a proof expected to exceed 60% of free space is skipped.
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ENCODE = os.path.join(HERE, "encode2.py")
DRAT = os.path.abspath(os.path.join(HERE, "..", "tools-drat-trim",
                                    "drat-trim.exe"))
WORK = os.path.join(HERE, "t2work")
LOGS = os.path.join(HERE, "logs")
CSV = os.path.join(HERE, "results_T2.csv")
HEADER = ["m", "solver", "status", "seconds", "proof_bytes", "drat_verdict",
          "cap_s", "cnf", "proof"]

FRONTIER_M = (43, 44, 45)
FRONTIER_SOLVERS = ("cadical195", "glucose42")
FRONTIER_CAP = 4 * 3600.0
CERT_M = (39, 40, 41, 42)
CERT_CAP = 6 * 3600.0
DRAT_CAP = 4 * 3600.0
MAXPROC = 8
POLL = 5.0


def free_bytes():
    if hasattr(os, "statvfs"):
        st = os.statvfs(WORK)
        return st.f_bavail * st.f_frsize
    import ctypes
    free = ctypes.c_ulonglong(0)
    root = os.path.splitdrive(os.path.abspath(WORK))[0] + "\\"
    ctypes.windll.kernel32.GetDiskFreeSpaceExW(
        ctypes.c_wchar_p(root), None, None, ctypes.byref(free))
    return free.value


class Row(object):
    def __init__(self, m, solver, cap):
        self.d = {"m": m, "solver": solver, "status": "", "seconds": "",
                  "proof_bytes": "", "drat_verdict": "", "cap_s": int(cap),
                  "cnf": "", "proof": ""}


def write_csv(rows):
    with open(CSV, "w") as fh:
        fh.write(",".join(HEADER) + "\n")
        for r in rows:
            fh.write(",".join(str(r.d[k]) for k in HEADER) + "\n")


def launch(task):
    """Start the child for `task`; open its console log."""
    tag = task["tag"]
    log = open(os.path.join(LOGS, "T2_" + tag + ".log"), "w")
    if task["kind"] == "drat":
        cmd = [DRAT, task["cnf"], task["proof"]]
        task["out"] = ""
    else:
        task["out"] = os.path.join(WORK, tag + ".json")
        cmd = [sys.executable, ENCODE, "--m", str(task["m"]), "--normal-form",
               "--solver", task["solver"], "--out", task["out"]]
        if task["proof"]:
            cmd += ["--cnf", task["cnf"], "--proof", task["proof"]]
    log.write(" ".join(cmd) + "\n")
    log.flush()
    task["logfh"] = log
    task["t0"] = time.time()
    task["deadline"] = task["t0"] + task["cap"]
    task["proc"] = subprocess.Popen(cmd, cwd=HERE, stdout=log,
                                    stderr=subprocess.STDOUT)
    print("[t2] start %s (cap %.0f s)" % (tag, task["cap"]), flush=True)


def drat_verdict(task):
    try:
        txt = open(os.path.join(LOGS, "T2_" + task["tag"] + ".log")).read()
    except IOError:
        return "no-log"
    if "s VERIFIED" in txt:
        return "VERIFIED"
    if "NOT VERIFIED" in txt:
        return "NOT VERIFIED"
    if "ERROR" in txt:
        return "ERROR"
    return "no-verdict"


def solve_rows(pending, rows, append_row):
    running = []
    while pending or running:
        while pending and len(running) < MAXPROC:
            task = pending.pop(0)
            if task.get("skip"):
                append_row(task["row"])
                continue
            launch(task)
            running.append(task)
        time.sleep(POLL)
        for task in list(running):
            proc = task["proc"]
            code = proc.poll()
            if code is None and time.time() <= task["deadline"]:
                continue
            expired = code is None
            if expired:
                proc.kill()
                proc.wait()
                code = -1
            task["logfh"].close()
            running.remove(task)
            row = task["row"]
            row.d["seconds"] = "%.1f" % (time.time() - task["t0"])

            if task["kind"] == "drat":
                row.d["drat_verdict"] = drat_verdict(task)
                append_row(row)
                print("[t2] drat %s -> %s" % (task["tag"],
                                              row.d["drat_verdict"]),
                      flush=True)
                continue

            got = {}
            if task["out"] and os.path.exists(task["out"]):
                try:
                    got = json.load(open(task["out"]))
                except ValueError:
                    got = {}
            if got.get("status"):
                row.d["status"] = got["status"]
                row.d["proof_bytes"] = got.get("proof_bytes", "")
            elif expired:
                row.d["status"] = "TIMEOUT"
                row.d["drat_verdict"] = "-"
            else:
                row.d["status"] = "CRASH(exit %s)" % code
                row.d["drat_verdict"] = "-"
            if row.d["status"] == "SAT":
                row.d["drat_verdict"] = "-"
                if got.get("matrix"):
                    path = os.path.join(HERE, "found_point_m%d_%s.json"
                                        % (task["m"], task["solver"]))
                    with open(path, "w") as fh:
                        json.dump({"m": task["m"], "solver": task["solver"],
                                   "matrix": got["matrix"]}, fh)
                    row.d["drat_verdict"] = "SAT:" + os.path.basename(path)
            print("[t2] done %s -> %s %.0f s"
                  % (task["tag"], row.d["status"], time.time() - task["t0"]),
                  flush=True)
            append_row(row)
            if row.d["status"] == "UNSAT" and task.get("proof"):
                pending.append(dict(tag="drat_m%d" % task["m"], kind="drat",
                                    m=task["m"], solver="drat-trim",
                                    proof=task["proof"], cnf=task["cnf"],
                                    cap=DRAT_CAP, row=row))


def main(argv=None):
    global MAXPROC, CERT_M, CSV
    ap = argparse.ArgumentParser()
    ap.add_argument("--frontier", action="store_true")
    ap.add_argument("--certs", action="store_true")
    ap.add_argument("--all", action="store_true",
                    help="frontier + certificates (default)")
    ap.add_argument("--maxproc", type=int, default=MAXPROC)
    ap.add_argument("--cert-ms", default="",
                    help="comma list overriding CERT_M; writes results_T2b.csv")
    args = ap.parse_args(argv)
    MAXPROC = args.maxproc
    if args.cert_ms:
        CERT_M = tuple(int(x) for x in args.cert_ms.split(","))
        CSV = os.path.join(HERE, "results_T2b.csv")
    if args.all:
        args.frontier = args.certs = True
    do_fr = args.frontier or not args.certs
    do_ce = args.certs or not args.frontier
    for d in (WORK, LOGS):
        if not os.path.isdir(d):
            os.makedirs(d)

    rows = []
    pending = []

    def append_row(row):
        if row not in rows:
            rows.append(row)
        write_csv(rows)

    if do_fr:
        for m in FRONTIER_M:
            for s in FRONTIER_SOLVERS:
                pending.append(dict(tag="fr_m%d_%s" % (m, s), kind="solve",
                                    m=m, solver=s, proof="", cnf="",
                                    cap=FRONTIER_CAP, row=Row(m, s,
                                                              FRONTIER_CAP)))
    if do_ce:
        expected = 200 * 1024 * 1024     # measured: m = 38 gave 99 MB
        for m in CERT_M:
            expected *= 3
            free = free_bytes()
            allowed = expected < 0.6 * free
            print("[t2] m=%d proof expected ~%.0f MB, free %.0f GB, disk rule "
                  "%s" % (m, expected / 1e6, free / 1e9,
                          "allows" if allowed else "SKIPS"), flush=True)
            row = Row(m, "cadical195-proof", CERT_CAP)
            if not allowed:
                row.d["status"] = "SKIPPED(disk)"
                row.d["drat_verdict"] = "-"
                pending.append(dict(tag="cert_m%d" % m, skip=True, row=row))
                continue
            proof = os.path.join(WORK, "nf_m%d.drat.bin" % m)
            cnf = os.path.join(WORK, "nf_m%d.cnf" % m)
            row.d["cnf"] = cnf
            row.d["proof"] = proof
            pending.append(dict(tag="cert_m%d" % m, kind="solve", m=m,
                                solver="cadical195", proof=proof, cnf=cnf,
                                cap=CERT_CAP, row=row))

    solve_rows(pending, rows, append_row)
    print("[t2] all tasks finished; %s written" % CSV, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
