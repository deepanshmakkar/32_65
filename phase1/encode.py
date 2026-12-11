"""SAT encodings for representations of relation algebra 32_65 (A_2).

Two encodings:

(a) POINT encoding.  m points, variables e(i,j,c) for i<j, c in {0,1,2}
    (0 = red = the flexible atom a, 1 = light blue b, 2 = dark blue c).
      * exactly one colour per edge;
      * no all-blue triangle (clause (e(i,j,0) v e(i,k,0) v e(j,k,0)));
      * needs: an edge of colour x must have every ordered pair (y,z) with
        (x,y,z) mandatory, i.e. with red in {x,y,z}; for x red all 9 pairs,
        for x blue the 5 pairs (r,r),(r,b),(r,c),(b,r),(c,r).
        Encoded with Tseitin variables over the witness k.
    Symmetry breaking (sound, stated):
      SB1 edge (0,1) is red.  Justification: for m >= 3 every triangle has a
          red edge, so some red edge exists; relabel its ends 0 and 1.
      SB2 the neighbourhood of vertex 0 is sorted by colour: all red
          neighbours come first, then all b, then all c (order r < b < c):
          clauses (not e(0,j,t2) v not e(0,j+1,t1)) for t1 > t2.
          Justification: permuting vertices with the same colour on 0 is
          free (vertex relabelling is a symmetry of the problem).
      SB1+SB2 are only added when the repository pre-colouring is NOT used;
      the repository pre-colouring is itself a (much stronger) normal form,
      and it is not compatible with SB2.
    Optional repository pre-colouring ("repo"): the sets R, Bl, Bd of
    `SAT solver 32_65.ipynb` (Figure 3/5 configuration frozen, units), see
    POINT_PRECOLOR_REPO.  This is what the published runs used; it is NOT
    applied by default because the red K6 on {0,1,10,11,12,13} is not derivable
    from Lemmas 12-15 for all m (see LOG.md).

(b) GROUP encoding.  Abelian group G = prod Z/n_i.  Colours of the Cayley
    colouring are constant on the orbits of x -> -x on G\\{0}, so one variable
    v(p,c) per orbit p and colour c, with exactly one colour per orbit.
    Conditions (derived in LOG.md; they are exactly the paper's `s(.,.)`
    conditions):
      * no forbidden cycle: for the pair of elements x,y of colours in {b,c}
        with x+y != 0, x+y must be red.  Equivalently for every triple
        {x, y, x+y} of nonzero group elements: the clause
        (red(x) v red(y) v red(x+y)),  because all-blue triples of the Cayley
        graph must be avoided.
      * needs: for every x != 0 of colour X and every pair (Y,Z) in
        NEEDS[X], some y with colour(y)=Y and colour(x-y)=Z.
    Tseitin variables are used for the witness disjunctions.
"""
import itertools

from check import AbelianGroup as _BaseGroup

RED, BLUE1, BLUE2 = 0, 1, 2
ALL_NEEDS = [(y, z) for y in (0, 1, 2) for z in (0, 1, 2)]
BLUE_NEEDS = [(0, 0), (0, 1), (0, 2), (1, 0), (2, 0)]
NEEDS = {RED: ALL_NEEDS, BLUE1: BLUE_NEEDS, BLUE2: BLUE_NEEDS}

# ---------------------------------------------------------------- point side
# Pre-colouring of `SAT solver 32_65.ipynb` (repo), copied verbatim.
POINT_PRECOLOR_REPO = {
    RED: {(0, 1)}
         | {(2, x) for x in range(3, 10)}
         | {(3, x) for x in range(4, 10)}
         | {(4, x) for x in range(5, 10)}
         | {(5, x) for x in range(6, 10)}
         | {(0, 10), (1, 10), (0, 11), (1, 11), (10, 11), (0, 12), (1, 12),
            (10, 12), (11, 12), (0, 13), (1, 13), (10, 13), (11, 13), (12, 13)},
    BLUE1: {(0, 2), (1, 2), (0, 3), (1, 4), (1, 6), (0, 7)},
    BLUE2: {(1, 3), (0, 4), (0, 5), (1, 5), (1, 8), (0, 9)},
}


class PointEncoding(object):
    """CNF for a point representation on m points."""

    def __init__(self, m, symbreak=True, precolor=False):
        assert m >= 3
        self.m = m
        self.symbreak = symbreak
        self.precolor = precolor
        self.nedge = m * (m - 1) // 2
        self.nvars = 3 * self.nedge          # colouring variables
        self.edge_index = {}
        k = 0
        for i in range(m):
            for j in range(i + 1, m):
                self.edge_index[(i, j)] = k
                k += 1
        if precolor:
            self._check_precolor_fits()
        self.families = []                   # (name, [clause, ...])
        self._build()

    # -- variables
    def e(self, i, j, c):
        if i > j:
            i, j = j, i
        return 1 + 3 * self.edge_index[(i, j)] + c

    def new_var(self):
        self.nvars += 1
        return self.nvars

    def _check_precolor_fits(self):
        for c, S in POINT_PRECOLOR_REPO.items():
            for (i, j) in S:
                if max(i, j) >= self.m:
                    raise ValueError("pre-colouring uses vertex %d >= m=%d"
                                     % (max(i, j), self.m))

    # -- clauses
    def _build(self):
        m = self.m
        add = self.families.append

        cl = []
        for (i, j) in sorted(self.edge_index):
            cl.append([self.e(i, j, 0), self.e(i, j, 1), self.e(i, j, 2)])
            cl.append([-self.e(i, j, 0), -self.e(i, j, 1)])
            cl.append([-self.e(i, j, 0), -self.e(i, j, 2)])
            cl.append([-self.e(i, j, 1), -self.e(i, j, 2)])
        add(("exactly-one-colour-per-edge", cl))

        cl = [[self.e(i, j, 0), self.e(i, k, 0), self.e(j, k, 0)]
              for i in range(m) for j in range(i + 1, m) for k in range(j + 1, m)]
        add(("no-all-blue-triangle", cl))

        # needs: Tseitin var per (edge, witness, colour pair); the same var is
        # shared by the guards of the edge colours that need that pair.
        self.needs_aux = {}
        cl = []
        for (i, j) in sorted(self.edge_index):
            for k in range(m):
                if k == i or k == j:
                    continue
                for (y, z) in ALL_NEEDS:
                    u = self.new_var()
                    self.needs_aux[(i, j, k, y, z)] = u
                    cl.append([-u, self.e(i, k, y)])
                    cl.append([-u, self.e(j, k, z)])
        add(("needs-witness-definitions", cl))

        cl = []
        for (i, j) in sorted(self.edge_index):
            for x in (0, 1, 2):
                for (y, z) in NEEDS[x]:
                    lits = [-self.e(i, j, x)]
                    for k in range(m):
                        if k == i or k == j:
                            continue
                        lits.append(self.needs_aux[(i, j, k, y, z)])
                    cl.append(lits)
        add(("needs-satisfied", cl))

        if self.precolor:
            for c, S in POINT_PRECOLOR_REPO.items():
                add(("precolor-%s" % "rbc"[c],
                     [[self.e(i, j, c)] for (i, j) in sorted(S)]))
        if self.symbreak:
            self._build_symbreak(add)

    def _build_symbreak(self, add):
        m = self.m
        add(("SB1-edge(0,1)-red", [[self.e(0, 1, 0)]]))
        cl = []
        for j in range(2, m - 1):
            for t1 in (1, 2):
                for t2 in range(0, t1):
                    cl.append([-self.e(0, j, t2), -self.e(0, j + 1, t1)])
        add(("SB2-sorted-neighbourhood-of-0", cl))

    # -- output
    def clause_stream(self):
        for (_name, cl) in self.families:
            for c in cl:
                yield c

    def family_stats(self):
        return [(name, len(cl)) for (name, cl) in self.families]

    def nclauses(self):
        return sum(len(cl) for (_n, cl) in self.families)

    def to_cnf(self):
        from pysat.formula import CNF
        cnf = CNF()
        for c in self.clause_stream():
            cnf.append(c)
        cnf.nv = self.nvars
        return cnf

    def matrix_from_model(self, model):
        """pysat model (list of literals) -> m x m colour matrix."""
        pos = set(l for l in model if l > 0)
        mat = [[-1] * self.m for _ in range(self.m)]
        for i in range(self.m):
            for j in range(i + 1, self.m):
                for c in (0, 1, 2):
                    if self.e(i, j, c) in pos:
                        mat[i][j] = mat[j][i] = c
                        break
        return mat


# ---------------------------------------------------------------- group side
class AbelianGroup(_BaseGroup):
    """Abelian group with a cached addition table and -x orbits.

    (Element arithmetic lives in check.AbelianGroup so that the checker and the
    encoder cannot drift apart.)
    """

    def __init__(self, moduli):
        _BaseGroup.__init__(self, moduli)
        self.addt = None
        self.index = {e: i for i, e in enumerate(self.elements())}

    def add_table(self):
        import numpy as np
        if self.addt is None:
            n = self.order
            t = np.zeros((n, n), dtype=np.int32)
            for i, x in enumerate(self.elements()):
                for j, y in enumerate(self.elements()):
                    t[i, j] = self.index[self.add(x, y)]
            self.addt = t
        return self.addt

    def orbits(self):
        """Orbits of x -> -x on G minus {0}; list of lists of element indices."""
        if getattr(self, "_orb", None) is None:
            zero = self.index[tuple(0 for _ in self.moduli)]
            seen = set()
            orbs = []
            for i, e in enumerate(self.elements()):
                if i == zero or i in seen:
                    continue
                j = self.index[self.neg(e)]
                orb = sorted({i, j})
                orbs.append(orb)
                seen.update(orb)
            self._orb = orbs
            self._orbof = {}
            for p, orb in enumerate(orbs):
                for i in orb:
                    self._orbof[i] = p
        return self._orb

    def orbit_of(self, i):
        """Orbit index of element index i; -1 for the identity."""
        self.orbits()
        return self._orbof.get(i, -1)

    def name(self):
        return "x".join("Z/%d" % md for md in self.moduli)


class GroupEncoding(object):
    """CNF for a group (Cayley) representation over an abelian group.

    Auxiliary variables are numbered locally inside each family (1..k) and are
    remapped to a global block by `clause_stream()` / `to_cnf()`.
    """

    def __init__(self, moduli, sum_free=True):
        import numpy as np
        self.grp = AbelianGroup(moduli)
        self.n = self.grp.order
        self.orbs = self.grp.orbits()
        self.p = len(self.orbs)
        self.ncolor = 3 * self.p
        self.nvars = self.ncolor
        self.addt = self.grp.add_table()
        self.orbarr = np.array([self.grp.orbit_of(i) for i in range(self.n)],
                               dtype=np.int32)
        self.sum_free = sum_free
        self._families = None

    def v(self, orb, c):
        return 1 + 3 * orb + c

    def red_lit(self, elem):
        return self.v(self.grp.orbit_of(elem), RED)

    # -- families; each family = (name, clauses, aux)
    #    clauses refer to aux vars as -u (u = local index, 1..k) and to
    #    colour vars normally; aux = [(u, lit_a, lit_b)] with u <-> a and b.
    def families(self):
        if self._families is None:
            self._families = list(self._gen_families())
        return self._families

    def _gen_families(self):
        import numpy as np
        n, P, A, orb = self.n, self.p, self.addt, self.orbarr

        # 1. exactly one colour per orbit
        cl = []
        for p in range(P):
            cl.append([self.v(p, 0), self.v(p, 1), self.v(p, 2)])
            cl.append([-self.v(p, 0), -self.v(p, 1)])
            cl.append([-self.v(p, 0), -self.v(p, 2)])
            cl.append([-self.v(p, 1), -self.v(p, 2)])
        yield ("exactly-one-colour-per-orbit", cl, [])

        # 2. no all-blue triangle in the Cayley graph: for x<y, x+y != 0
        if self.sum_free:
            cl = []
            seen = set()
            for x in range(1, n):
                row = A[x]
                for y in range(x + 1, n):
                    z = int(row[y])
                    if z == 0 or y == 0:
                        continue
                    key = (int(orb[x]), int(orb[y]), int(orb[z]))
                    if key in seen:
                        continue
                    seen.add(key)
                    cl.append([self.red_lit(x), self.red_lit(y), self.red_lit(z)])
            yield ("no-all-blue-triangle", cl, [])

        # 3. needs: for x != 0 of colour X and every pair (Y,Z) in NEEDS[X],
        #    some y != 0, x with colour(y)=Y and colour(x-y)=Z.  One family per
        #    (x, Y, Z) with all 9 pairs; the aux vars are shared by the three
        #    possible colours X of x and the guard uses -v(X, X).
        position = np.arange(n, dtype=np.int32)
        for x in range(1, n):
            X = int(orb[x])
            row = A[x]
            for (Y, Z) in ALL_NEEDS:
                ys = position[(row != 0) & (position != 0) & (position != x)]
                if len(ys) == 0:
                    continue
                seen = {}
                for y, z in zip(ys.tolist(), row[ys].tolist()):
                    key = (int(orb[y]), int(orb[z]))
                    if key not in seen:
                        seen[key] = (y, z)
                aux, cl = [], []
                us = []
                for u, ((py, pz), _yz) in enumerate(seen.items(),
                                                   start=self.ncolor + 1):
                    a, b = self.v(py, Y), self.v(pz, Z)
                    aux.append((u, a, b))
                    cl.append([-u, a])
                    cl.append([-u, b])
                    us.append(u)
                for xc in (0, 1, 2):
                    if (Y, Z) in NEEDS[xc]:
                        cl.append([-self.v(X, xc)] + us)
                yield ("needs-x%d-%d%d" % (x, Y, Z), cl, aux)

    # -- CNF output
    def clause_stream(self):
        """Yield global-integer clauses; aux vars are placed after the colour
        variables.  self.nvars is updated to the total variable count."""
        offset = self.ncolor
        cache = {}
        for (name, cl, aux) in self.families():
            if aux:
                cache = {u: offset + i + 1 for i, (u, _a, _b) in enumerate(aux)}
                offset += len(aux)
                self.nvars = offset
            for c in cl:
                yield [cache[-l] * -1 if (l < 0 and -l in cache) else
                       (cache[l] if l in cache else l) for l in c]

    def nclauses(self):
        return sum(len(cl) for (_n, cl, _a) in self.families())

    def to_cnf(self):
        from pysat.formula import CNF
        cnf = CNF()
        for c in self.clause_stream():
            cnf.append(c)
        cnf.nv = self.nvars
        return cnf

    def stats(self):
        """Counts only; streams the families (no materialisation)."""
        nf = ncl = naux = 0
        for (_n, cl, a) in self._gen_families():
            nf += 1
            ncl += len(cl)
            naux += len(a)
        return {"order": self.n, "orbits": self.p,
                "colour_vars": self.ncolor,
                "families": nf, "clauses": ncl, "aux_vars": naux}


def assign_group_vars(enc, R, B, C):
    """Colour assignment: dict var -> bool for the *colour* variables."""
    grp = enc.grp
    col = {}
    for S, c in ((R, RED), (B, BLUE1), (C, BLUE2)):
        for x in S:
            col[grp.index[x]] = c
    vals = {}
    for p, orb in enumerate(enc.orbs):
        cs = {col[i] for i in orb}
        if len(cs) != 1:
            raise ValueError("orbit %d is not monochromatic" % p)
        vals[enc.v(p, cs.pop())] = True
    return vals


def verify_group_assignment(enc, R, B, C, verbose=False, max_families=None):
    """Evaluate every clause of the group CNF under the assignment induced by
    the partition (R,B,C); aux vars take the value of their definition
    (u <-> a and b).  Returns (ok, stats, violations)."""
    import time
    t0 = time.time()
    colvals = assign_group_vars(enc, R, B, C)
    nclauses = 0
    violations = []
    names = 0
    for (name, cl, aux) in enc._gen_families():
        names += 1
        if max_families is not None and names > max_families:
            break
        auxval = {u: (colvals.get(a, False) and colvals.get(b, False))
                  for (u, a, b) in aux}
        for c in cl:
            nclauses += 1
            sat = False
            for l in c:
                if l > 0:
                    t = colvals.get(l, False) or auxval.get(l, False)
                else:
                    t = not (colvals.get(-l, False) or auxval.get(-l, False))
                if t:
                    sat = True
                    break
            if not sat and len(violations) < 10:
                violations.append((name, c[:8]))
        if verbose and names % 2000 == 0:
            print("  %d families, %d clauses, %.1fs"
                  % (names, nclauses, time.time() - t0), flush=True)
    dt = time.time() - t0
    return (len(violations) == 0,
            {"clauses_checked": nclauses, "families_checked": names,
             "seconds": round(dt, 2)}, violations)
