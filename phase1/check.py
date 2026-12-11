"""Independent checker for representations of relation algebra 32_65 (A_2).

Definitions (confirmed against Alm et al., arXiv:1911.00620v3, Sections 1-2
and against github.com/algorithmachine/RA-32-of-65):

  Atoms: 1', a (red, flexible), b (light blue), c (dark blue), all symmetric.
  Diversity cycles (ordered triples of diversity atoms): a cycle is FORBIDDEN
  iff it uses no red atom, i.e. all 8 triples from {b,c}^3 are forbidden, and
  MANDATORY iff at least one component is red (the atom a is flexible and
  "32_65 has the mandatory cycles required to make a flexible and no others",
  paper Section 1).

  NOTE: research/STEP09_C15.md states "Forbidden diversity cycles: bbb and ccc.
  Every other diversity cycle is mandatory". That is wrong: it makes bbc and
  bcc mandatory, whereas the paper forbids every cycle not involving a. We use
  the paper's condition, which is also exactly what the repository's SAT
  encoding and its verification code (`s(b,c)==a`) enforce.

Colours are encoded 0 = red (a), 1 = light blue (b), 2 = dark blue (c).

A square representation on m points is a colouring of the edges of K_m by
{r,b,c} with, for every ordered pair of colours (y,z) and every edge {u,v} of
colour x:
  (i) no triangle is entirely blue (i.e. x,y,z not all in {b,c}),
  (ii) if (x,y,z) is mandatory, there is a point w (w not in {u,v}) with
       colour(u,w) = y and colour(w,v) = z.
"""
import json
import sys

RED, BLUE1, BLUE2 = 0, 1, 2
NAMES = {0: "r", 1: "b", 2: "c"}

# needs[x] = list of ordered pairs (y, z) that edge colour x must witness
ALL_NEEDS = [(y, z) for y in (0, 1, 2) for z in (0, 1, 2)]
BLUE_NEEDS = [(0, 0), (0, 1), (0, 2), (1, 0), (2, 0)]  # every cycle through r
NEEDS = {RED: ALL_NEEDS, BLUE1: BLUE_NEEDS, BLUE2: BLUE_NEEDS}

# allowed (mandatory) cycles: any triple containing red
ALLOWED = {(x, y, z) for x in (0, 1, 2) for y in (0, 1, 2) for z in (0, 1, 2)
           if RED in (x, y, z)}


def _bad(msg, out, limit):
    out.append(msg)
    return len(out) >= limit


def needs_matrix_ok(mat, limit=10):
    """Vectorised version of the point conditions.

    mat: m x m int array, mat[i][j] in {0,1,2} for i != j, diagonal ignored.
    Returns (ok, failures).  A witness w must differ from both endpoints, so
    the diagonal is set to -1 and can never match a needed colour.
    """
    import numpy as np

    out = []
    m = len(mat)
    if m == 0:
        return True, out
    EA = np.array(mat, dtype=np.int16, copy=True)
    np.fill_diagonal(EA, -1)
    # symmetry and value range
    upper = np.triu(EA, 1)
    if not np.array_equal(upper, np.tril(EA, -1).T):
        bad = np.argwhere(upper != np.tril(EA, -1).T)
        for i, j in bad[:limit]:
            out.append("asymmetric edge (%d,%d)" % (i, j + 1))
        return False, out

    if upper.size and (upper.min() < 0 or upper.max() > 2):
        out.append("colour outside {0,1,2}")
        return False, out

    # (i) no all-blue triangle: two blue edges may not share a blue neighbour
    B = ((EA == 1) | (EA == 2)).astype(np.float32)
    BB = B @ B
    bad = np.argwhere((B > 0) & (BB > 0))
    if len(bad):
        for i, j in bad[:limit]:
            ks = np.nonzero(B[i] * B[j])[0]
            out.append("all-blue triangle (%d,%d,%d)" % (i, ks[0], j))
        return False, out

    # (ii) needs
    for x in (0, 1, 2):
        ex = (EA == x)
        if not ex.any():
            continue
        for (y, z) in NEEDS[x]:
            P = ((EA == y).astype(np.float32) @ (EA == z).astype(np.float32))
            bad = np.argwhere(ex & (P <= 0))
            if len(bad):
                for i, j in bad[:limit]:
                    out.append(
                        "needs: edge (%d,%d) colour %s lacks witness (%s,%s)"
                        % (i, j, NAMES[x], NAMES[y], NAMES[z]))
                return False, out
    return True, out


def check_point(m, colour, limit=10):
    """colour(i,j) -> 0/1/2 for i != j.  Returns (ok, list of failures)."""
    mat = [[colour(i, j) if i != j else -1 for j in range(m)] for i in range(m)]
    return needs_matrix_ok(mat, limit)


def check_matrix(mat):
    return needs_matrix_ok(mat)


# ---------------------------------------------------------------- group side
class AbelianGroup:
    """G = prod Z/n_i.  An element is a tuple of residues.  0 is the identity."""

    def __init__(self, moduli):
        self.moduli = tuple(moduli)

    @property
    def order(self):
        n = 1
        for md in self.moduli:
            n *= md
        return n

    def elements(self):
        els = [()]
        for md in self.moduli:
            els = [e + (r,) for e in els for r in range(md)]
        return els

    def add(self, x, y):
        return tuple((a + b) % md for a, b, md in zip(x, y, self.moduli))

    def neg(self, x):
        return tuple((-a) % md for a, md in zip(x, self.moduli))

    def sub(self, x, y):
        return self.add(x, self.neg(y))

    def key(self, x):
        """Integer encoding of an element (mixed radix)."""
        k = 0
        for a, md in zip(x, self.moduli):
            k = k * md + a
        return k


def check_partition(grp, R, B, C, trivial_only=False):
    """Check that R,B,C partition G\\{0} into symmetric sets and that the
    induced Cayley colouring is a representation.

    Returns (ok, failures, point_result).
    """
    out = []
    zero = tuple(0 for _ in grp.moduli)
    n = grp.order
    R, B, C = set(R), set(B), set(C)
    if (len(R) + len(B) + len(C)) != n - 1 or (R & B) or (R & C) or (B & C):
        return False, ["R,B,C do not partition G\\{0}"], None
    if zero in R or zero in B or zero in C:
        return False, ["identity in a colour class"], None
    for S, nm in ((R, "R"), (B, "B"), (C, "C")):
        for x in S:
            if grp.neg(x) not in S:
                out.append("%s not symmetric: missing -%r" % (nm, x))
                if len(out) > 10:
                    return False, out, None
    if out:
        return False, out, None

    col = {}
    for x in R:
        col[x] = RED
    for x in B:
        col[x] = BLUE1
    for x in C:
        col[x] = BLUE2

    def colour(i, j):
        a, b = els[i], els[j]
        return col[grp.sub(b, a)]

    els = grp.elements()
    idx = {e: i for i, e in enumerate(els)}
    ok, fails = check_point(n, colour)
    # additional, group-specific structure: colour depends only on x = b - a,
    # which check_point already validates implicitly; verify directly too.
    for x in range(n):
        for y in range(n):
            if x != y and colour(x, y) != col[grp.sub(els[y], els[x])]:
                fails.append("cayley inconsistency")
                return False, fails, (ok, fails)
    return ok, fails, (ok, fails)


# ------------------------------------------------ the known 1024 point rep
# light blue atom of the (Z/2)^10 representation, from paper Section 2 (same
# list as repo/32_65-VICTORY.txt)
B1024 = [127, 223, 239, 251, 253, 255, 367, 375, 381, 382, 431, 443, 446, 471,
         475, 477, 478, 487, 491, 494, 499, 505, 509, 607, 635, 637, 639, 701,
         702, 703, 719, 727, 733, 734, 743, 750, 751, 758, 763, 766, 815, 823,
         827, 829, 847, 859, 862, 863, 877, 879, 883, 886, 887, 890, 893, 894,
         919, 923, 925, 927, 935, 941, 943, 949, 950, 953, 954, 958, 979, 981,
         982, 990, 991, 995, 1001, 1002, 1003, 1005, 1011, 1012, 1013, 1014,
         1015, 1016, 1017, 1019, 1021, 1022]


def rep_1024():
    """Return (moduli, R, B, C) for the (Z/2)^10 representation of 32_65."""
    grp = AbelianGroup([2] * 10)
    els = grp.elements()
    k_of = {e: grp.key(e) for e in els}
    e_of = {grp.key(e): e for e in els}
    zero = tuple(0 for _ in grp.moduli)
    B = {e_of[k] for k in B1024}
    BB = {grp.add(x, y) for x in B for y in B}
    R = {e for e in BB if e != zero}
    C = {e for e in els if e != zero} - R - B
    assert len(R) + len(B) + len(C) == 1023
    return grp, R, B, C


# ---------------------------------------------------------------------- CLI
def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "point":
        data = json.load(open(argv[2]))
        ok, fails = check_matrix(data["matrix"])
        print("m=%d ok=%s" % (len(data["matrix"]), ok))
        for f in fails:
            print("  " + f)
        return 0 if ok else 1
    if cmd == "group":
        data = json.load(open(argv[2]))
        grp = AbelianGroup(data["moduli"])
        dec = lambda L: [tuple(e) for e in L]
        ok, fails, _ = check_partition(grp, dec(data["R"]), dec(data["B"]),
                                       dec(data["C"]))
        print("%s order=%d ok=%s" % (data["moduli"], grp.order, ok))
        for f in fails:
            print("  " + f)
        return 0 if ok else 1
    if cmd == "known1024":
        grp, R, B, C = rep_1024()
        ok, fails, _ = check_partition(grp, R, B, C)
        print("(Z/2)^10 known representation: ok=%s |R|=%d |B|=%d |C|=%d"
              % (ok, len(R), len(B), len(C)))
        for f in fails[:10]:
            print("  " + f)
        return 0 if ok else 1
    print("unknown command %r" % cmd)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
