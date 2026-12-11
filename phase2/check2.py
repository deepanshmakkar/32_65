"""Independent checker for representations of relation algebra 32_65 (phase 2, T1).

Written from scratch from the definition in `research/STEP10_C15P2.md`
(NOT derived from `c15/phase1/check.py`; that file is only ever executed as an
external oracle in `test2.py`).

Definition used here, literally:

  A representation on m points is a colouring of the edges of K_m with the
  colours r (0, the flexible/red atom a), b (1, light blue) and c (2, dark
  blue) such that

    (i)  every triangle of points has at least one red edge;
    (ii) for every edge {u,v} of colour x and every ordered pair (y,z) of
         colours such that the triangle (x,y,z) contains a red edge, there is
         a point w, w not in {u,v}, with colour(u,w) = y and colour(w,v) = z.

Nothing else is assumed: symmetry of the edge colouring (it is a colouring of
the *edges* of K_m), colours in {0,1,2}, and the two conditions above.  Points
in a pair from (ii) is quantified over both orientations of {u,v} by taking all
ordered (y,z); since the colouring is symmetric this is the same set of
conditions as quantifying the orientation together with its reverse.

API
    pairs_needed(x)                    -> list of (y,z) that colour x must witness
    check_matrix(mat, needs=None, limit=8) -> (ok, [failure strings])
    colour_matrix(fn, m)               -> matrix from a function of two indices

`mat` is an m x m list/array with mat[i][j] = colour of edge {i,j} for i != j;
the diagonal is ignored (any value).
"""

RED, B1, B2 = 0, 1, 2
NAME = {0: "r", 1: "b", 2: "c"}


def pairs_needed(x, drop=None):
    """Ordered (y,z) with a red in the triple (x,y,z).

    `drop` = (x0, y0, z0) removes the single family (x0,(y0,z0)); used by the
    relaxed instances of T1 test 2 only.
    """
    out = [(y, z) for y in (0, 1, 2) for z in (0, 1, 2) if RED in (x, y, z)]
    if drop is not None:
        x0, y0, z0 = drop
        if x == x0:
            out = [p for p in out if p != (y0, z0)]
    return out


def colour_matrix(fn, m):
    """m x m matrix from fn(i, j) (only called for i != j)."""
    mat = [[-1] * m for _ in range(m)]
    for i in range(m):
        for j in range(i + 1, m):
            c = fn(i, j)
            mat[i][j] = mat[j][i] = c
    return mat


def _validate(mat, limit):
    """Square, symmetric, values in {0,1,2}.  Returns (failures, m)."""
    m = len(mat)
    bad = []
    for i in range(m):
        if len(mat[i]) != m:
            return ["row %d has length %d, expected %d" % (i, len(mat[i]), m)], m
    for i in range(m):
        for j in range(i + 1, m):
            a, b = mat[i][j], mat[j][i]
            if a != b:
                bad.append("(i,j)=(%d,%d): mat[i][j]=%s but mat[j][i]=%s"
                           % (i, j, a, b))
                if len(bad) >= limit:
                    return bad, m
            for v in (a, b):
                if v not in (0, 1, 2):
                    bad.append("(%d,%d) has colour %s outside {0,1,2}"
                               % (i, j, v))
                    if len(bad) >= limit:
                        return bad, m
    return bad, m


def check_matrix(mat, needs=None, limit=8):
    """(ok, failures).  `needs` maps a colour to a list of (y,z) pairs."""
    if needs is None:
        needs = {x: pairs_needed(x) for x in (0, 1, 2)}
    fails, m = _validate(mat, limit)
    if fails:
        return False, fails
    if m < 2:
        return True, []          # no edge, so nothing is required

    # neighbour sets per colour: nbr[i][c] = {j != i : colour(i,j) = c}
    nbr = [[set() for _ in range(3)] for _ in range(m)]
    for i in range(m):
        row = mat[i]
        for j in range(m):
            if i != j:
                nbr[i][row[j]].add(j)

    nonred = [nbr[i][B1] | nbr[i][B2] for i in range(m)]

    # (i) no triangle with all three edges in {b,c}
    for i in range(m):
        ni = nonred[i]
        for j in ni:
            if j <= i:
                continue
            common = ni & nonred[j]
            common.discard(i)
            common.discard(j)
            if common:
                k = min(common)
                fails.append("(i) all-blue triangle (%d,%d,%d): %s,%s,%s"
                             % (i, j, k, NAME[mat[i][j]], NAME[mat[i][k]],
                                NAME[mat[j][k]]))
                if len(fails) >= limit:
                    return False, fails

    # (ii) every edge of colour x witnesses every needed (y,z)
    for i in range(m):
        for j in range(i + 1, m):
            x = mat[i][j]
            for (y, z) in needs[x]:
                w = (nbr[i][y] & nbr[j][z])
                w.discard(i)
                w.discard(j)
                if not w:
                    fails.append("(ii) edge (%d,%d) colour %s lacks witness "
                                 "(x0-w=%s, w-x1=%s)"
                                 % (i, j, NAME[x], NAME[y], NAME[z]))
                    if len(fails) >= limit:
                        return False, fails
    return (not fails), fails


# --------------------------------------------------------------- normal form
# The 39 literals of the phase-2 normal form, derived in this file's comment
# and re-derived in LOG.md: a red edge 0-1 whose eight distinct needs-witnesses
# are named 2..9, plus what condition (i) forces from those two points.
#
#   2 = (b,b)  3 = (b,c)  4 = (c,b)  5 = (c,c)      (blue-blue needs of 0-1)
#   6 = (r,b)  7 = (b,r)  8 = (r,c)  9 = (c,r)      (mixed needs of 0-1)
#
# colour(u,w) = first letter, colour(w,v) = second letter.
NF_BLUE1 = [(0, 2), (1, 2), (0, 3), (1, 4), (1, 6), (0, 7)]
NF_BLUE2 = [(1, 3), (0, 4), (0, 5), (1, 5), (1, 8), (0, 9)]
NF_RED = ([(0, 1), (0, 6), (1, 7), (0, 8), (1, 9)]
          + [(2, 3), (2, 4), (2, 5), (3, 4), (3, 5), (4, 5)]          # red K4
          + [(a, b) for a in (2, 3, 4, 5) for b in (6, 7, 8, 9)])     # cross


def normal_form_units():
    """[(i, j, colour)] for the 39 frozeen edge colours."""
    u = [(i, j, RED) for (i, j) in NF_RED]
    u += [(i, j, B1) for (i, j) in NF_BLUE1]
    u += [(i, j, B2) for (i, j) in NF_BLUE2]
    return u
