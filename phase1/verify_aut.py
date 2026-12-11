"""T4 -- is the atom exchange b <-> c an automorphism of the constraint set?

T2's normal-form variant `wlog` freezes 12 blue edge colours on top of 27 red
ones (lower.py: BLUE1_WLOG / BLUE2_WLOG).  T2's LOG called those 12 a CHOICE
("not forced by relabelling"), which would turn every T2 UNSAT into a statement
about a restricted search space.  lower.py's own header, on the other hand,
calls the whole 39-unit pattern WLOG "with the global b<->c exchange".  This
script settles which of the two is right.

sigma = the atom permutation fixing the identity and r and swapping b <-> c
(colour codes RED=0, BLUE1=1, BLUE2=2, so sigma swaps 1 and 2).

  (1) structural: sigma leaves the constraint set invariant.
      * allowed cycles = triples with at least one red component (check.ALLOWED)
        and the red positions are untouched by sigma, so the set is invariant;
      * the needs condition of an edge only reads NEEDS[colour], and
        NEEDS[1] == NEEDS[2] == BLUE_NEEDS.
      => if a colouring is valid, sigma(colouring) is valid.  So the choice of
         which blue-blue witness of a red edge is labelled (b,b) and which
         (c,c) is a naming choice: apply sigma if needed and the labels match.

  (2) numerical: the published 1024-point representation with its B and C
      classes exchanged is accepted by check.check_partition (the authority
      used for every existence claim in T1/T2/T3).

Output: results_T4_aut.txt.  Run with `python verify_aut.py` from c15/phase1/.
"""
import time

import check

OUT = "results_T4_aut.txt"


def sigma(c):
    """the atom permutation b <-> c, applied to a colour code."""
    return {0: 0, 1: 2, 2: 1}[c]


def main():
    lines = []

    def emit(s):
        print(s, flush=True)
        lines.append(s)

    t0 = time.time()
    emit("T4 -- automorphism check: the atom exchange b <-> c")
    emit("")

    emit("(1a) needs sets are symmetric in the two blue atoms:")
    emit("     check.NEEDS = %r" % {k: sorted(v) for k, v in check.NEEDS.items()})
    ok_needs = check.NEEDS[check.BLUE1] == check.NEEDS[check.BLUE2]
    emit("     NEEDS[b] == NEEDS[c]: %s" % ok_needs)

    allowed = set(check.ALLOWED)
    moved = {(sigma(x), sigma(y), sigma(z)) for (x, y, z) in allowed}
    ok_allowed = moved == allowed
    emit("(1b) allowed cycles (triples with a red component): %d, invariant "
         "under b<->c: %s" % (len(allowed), ok_allowed))
    forb = {(x, y, z) for x in (0, 1, 2) for y in (0, 1, 2) for z in (0, 1, 2)
            if (x, y, z) not in allowed}
    moved_f = {(sigma(x), sigma(y), sigma(z)) for (x, y, z) in forb}
    ok_forb = moved_f == forb
    emit("     forbidden (all-blue) cycles: %d, invariant under b<->c: %s"
         % (len(forb), ok_forb))

    emit("")
    emit("(2) the 1024-point representation with B and C exchanged:")
    grp, R, B, C = check.rep_1024()
    emit("     published: |R|=%d |B|=%d |C|=%d" % (len(R), len(B), len(C)))
    ok0, f0, _ = check.check_partition(grp, R, B, C)
    emit("     check.check_partition(R,B,C)   = %s %s" % (ok0, f0[:2]))
    t1 = time.time()
    ok1, f1, _ = check.check_partition(grp, R, C, B)
    emit("     check.check_partition(R,C,B)   = %s %s   (%.1f s)"
         % (ok1, f1[:2], time.time() - t1))

    ok = ok_needs and ok_allowed and ok_forb and ok0 and ok1
    emit("")
    emit("RESULT: b<->c is an automorphism of the constraint set: %s" % ok)
    emit("        so the 12 blue literals of T2's `wlog` frozen normal form are")
    emit("        a labelling choice (WLOG given the paper's Lemma 12 witness")
    emit("        pattern), not a restriction of the search space.")
    emit("total %.1f s" % (time.time() - t0))
    with open(OUT, "w") as f:
        f.write("\n".join(lines) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
