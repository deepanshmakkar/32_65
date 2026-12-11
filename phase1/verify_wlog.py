"""Check that T2's frozen normal forms are compatible with the known
1024-point representation of 32_65.

The point encoding at m = 1024 is far too big to build (its need variables are
edges x witnesses x 9, about 4.8e9), so instead of evaluating the CNF I check,
directly on a real representation, exactly what the frozen units and the row
ordering claim:

  1. build the published (Z/2Z)^10 Cayley colouring of 1024 points and confirm
     `check.check_matrix` accepts it;
  2. pick a red edge x0x1 and find nine distinct witnesses of its nine needs,
     relabel so that the edge is (0,1) and witness k sits at vertex 2+k in the
     order of the need it witnesses -- the Figure 3 configuration that the
     variants freeze;
  3. check every frozen unit of every variant against the relabelled matrix;
  4. sort the remaining 1014 vertices by their colour row to {0,...,9} and check
     that the resulting relabelling satisfies the rowlex family;
  5. re-run `check.check_matrix` on the relabelled matrix, i.e. the frozen units
     and the row ordering hold simultaneously in a genuine representation.

If this passes, an UNSAT result under the frozen units plus rowlex is not an
artefact of an over-restrictive normal form.

usage: python verify_wlog.py            (add --quick to skip the 1024 checker)
"""
import sys
import time

import check
from encode import RED, BLUE1, BLUE2
from lower import VARIANTS

M = 1024

# the nine needs of a red edge, in the order the variants call x2,...,x9
ORDER = [(1, 1), (1, 2), (2, 1), (2, 2), (0, 1), (1, 0), (0, 2), (2, 0)]


def build_1024():
    """Vertices 0..1023 as 10-bit vectors, colours from the published B set."""
    grp, R, B, C = check.rep_1024()
    Rk = {grp.key(e) for e in R}
    Bk = {grp.key(e) for e in B}
    mat = [[-1] * M for _ in range(M)]
    for i in range(M):
        row = mat[i]
        for j in range(i + 1, M):
            d = i ^ j
            c = RED if d in Rk else (BLUE1 if d in Bk else BLUE2)
            mat[i][j] = mat[j][i] = c
    return mat


def witnesses(mat, a, b):
    """For each of the nine needs (y,z) of edge (a,b) pick a witness vertex."""
    seen = {}
    for k in range(M):
        if k in (a, b):
            continue
        y, z = mat[a][k], mat[b][k]
        seen.setdefault((y, z), []).append(k)
    return seen


def find_canonical_edge(mat):
    """Return (a, b, [w2..w9]) with nine distinct witnesses, or None."""
    for a in range(M):
        for b in range(a + 1, M):
            if mat[a][b] != RED:
                continue
            seen = witnesses(mat, a, b)
            pick = []
            for need in ORDER:
                cand = [k for k in seen.get(need, []) if k not in pick]
                if not cand:
                    break
                pick.append(cand[0])
            else:
                if len(set(pick)) == 8 and a not in pick and b not in pick:
                    return a, b, pick
    return None


def red_k6_extension(mat, block):
    """Four vertices red to every vertex of `block` and to each other."""
    cand = [v for v in range(M) if v not in block
            and all(mat[v][u] == RED for u in block)]
    conn = {v: {w for w in cand if w != v and mat[v][w] == RED} for v in cand}
    cand.sort(key=lambda v: -len(conn[v]))
    for i, v1 in enumerate(cand):
        for v2 in cand[i + 1:]:
            if v2 not in conn[v1]:
                continue
            inner = conn[v1] & conn[v2]
            inner.discard(v2)
            for v3 in sorted(inner):
                inner3 = inner & conn[v3]
                for v4 in sorted(inner3):
                    if v4 != v3:
                        return [v1, v2, v3, v4]
    return None


def relabel(mat, perm):
    n = len(perm)
    out = [[-1] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            out[i][j] = out[j][i] = mat[perm[i]][perm[j]]
    return out


def main(argv):
    quick = "--quick" in argv
    t0 = time.time()
    print("building the 1024-point representation ...", flush=True)
    mat = build_1024()
    print("  %.1f s" % (time.time() - t0), flush=True)
    if not quick:
        ok, fails = check.check_matrix(mat)
        print("  check.check_matrix(1024 points) = %s (%d failures, %.1f s)"
              % (ok, len(fails), time.time() - t0), flush=True)
        if not ok:
            print("  FAIL", fails[:3])
            return 1

    found = find_canonical_edge(mat)
    if found is None:
        print("no red edge with nine distinct witnesses found -- FAIL")
        return 1
    a, b, pick = found
    print("red edge %d-%d, witnesses %s" % (a, b, pick), flush=True)

    # 3. relabel to the Figure 3 form and test every variant's frozen units
    perm0 = [a, b] + pick
    for variant, (red, blue1, blue2, frozen) in sorted(VARIANTS.items()):
        fr = sorted(frozen)
        # positions 0..9 hold the Figure 3 block; a variant that also freezes
        # 10..13 needs four more vertices red to 0, 1 and each other (a red K6)
        perm = list(perm0)
        if 13 in fr:
            k6 = red_k6_extension(mat, perm0)
            if k6 is None:
                print("  %-6s no red K6 extends the frozen edge in this "
                      "representation -- cannot embed" % variant, flush=True)
                continue
            perm += k6
        assert len(perm) == len(fr), (variant, len(perm), len(fr))
        free = [v for v in range(M) if v not in perm]
        perm += free
        assert len(perm) == M == len(set(perm)), (variant, len(perm))
        mat2 = relabel(mat, perm)
        bad = []
        for c, S in ((RED, red), (BLUE1, blue1), (BLUE2, blue2)):
            for (i, j) in sorted(S):
                if mat2[i][j] != c:
                    bad.append(((i, j), "crb"[c], "crb"[mat2[i][j]]))
        print("  %-6s frozen units: %d checked, %d violated"
              % (variant, len(red) + len(blue1) + len(blue2), len(bad)),
              flush=True)
        if bad:
            print("   e.g.", bad[:5])

        # 4. rowlex: sort the free vertices by their row to the frozen block
        head = perm[:len(fr)]
        tail = perm[len(fr):]
        rows = [[mat2[len(fr) + t][f] for f in fr] for t in range(len(tail))]
        order = sorted(range(len(tail)), key=lambda t: rows[t])
        perm2 = head + [tail[t] for t in order]
        mat3 = relabel(mat, perm2)
        rows3 = [[mat3[v][f] for f in fr] for v in range(len(fr), M)]
        sorted_ok = all(rows3[t] <= rows3[t + 1] for t in range(len(rows3) - 1))
        frozen_ok = all(mat3[i][j] == c for c, S in
                        ((RED, red), (BLUE1, blue1), (BLUE2, blue2))
                        for (i, j) in S)
        print("  %-6s after sorting free vertices: rowlex=%s frozen units=%s"
              % (variant, sorted_ok, frozen_ok), flush=True)
        if not quick:
            ok3, fails3 = check.check_matrix(mat3)
            print("  %-6s check.check_matrix on the relabelled matrix = %s "
                  "(%d failures)" % (variant, ok3, len(fails3)), flush=True)
    print("done in %.1f s" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
