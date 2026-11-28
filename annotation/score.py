#!/usr/bin/env python
"""
Score the manual annotation (after both annotators have finished and disagreements are adjudicated).

  python score.py sample_key.csv annotator_A.csv annotator_B.csv [adjudicated.csv]

Reports
  * inter-annotator agreement on has_ellipsis (Cohen's kappa, raw agreement) and per type (kappa)
  * if adjudicated.csv is given (same format, final labels): precision, recall, F1 with 95% Wilson
    intervals for (i) the cue detector and (ii) the treebank-derived labels, per type and per source
    (HDTB vs IndicCorp), weighted back to the population by the stratum sampling fractions if
    --weights is supplied (otherwise unweighted, sample-level figures).
"""
import csv, math, sys
from collections import Counter, defaultdict


def read(p):
    with open(p, encoding="utf-8") as f:
        return {r["item_id"]: r for r in csv.DictReader(f)}


def yn(v):
    v = (v or "").strip().lower()
    return {"yes": 1, "y": 1, "हाँ": 1, "no": 0, "n": 0, "नहीं": 0}.get(v)


def types(v):
    return {t.strip().upper().replace(" ", "_") for t in (v or "").split(";") if t.strip()}


def kappa(pairs):
    pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
    n = len(pairs)
    if not n:
        return float("nan"), 0, float("nan")
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return ((po - pe) / (1 - pe) if pe < 1 else 1.0), n, po


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def prf(gold, pred):
    tp = sum(g and p for g, p in zip(gold, pred)); fp = sum(p and not g for g, p in zip(gold, pred))
    fn = sum(g and not p for g, p in zip(gold, pred))
    P = tp / (tp + fp) if tp + fp else float("nan"); R = tp / (tp + fn) if tp + fn else float("nan")
    F = 2 * P * R / (P + R) if P == P and R == R and P + R else float("nan")
    return tp, fp, fn, P, R, F, wilson(tp, tp + fp), wilson(tp, tp + fn)


def main():
    key, A, B = read(sys.argv[1]), read(sys.argv[2]), read(sys.argv[3])
    ids = sorted(set(key) & set(A) & set(B))
    k, n, po = kappa([(yn(A[i]["has_ellipsis (yes/no/unsure)"]), yn(B[i]["has_ellipsis (yes/no/unsure)"])) for i in ids])
    print(f"has_ellipsis: n={n}  raw agreement={po:.3f}  Cohen's kappa={k:.3f}")
    alltypes = set()
    for i in ids:
        alltypes |= types(A[i]["types (semicolon-separated, see guidelines)"]) | types(B[i]["types (semicolon-separated, see guidelines)"])
    for t in sorted(alltypes):
        k, n, po = kappa([(t in types(A[i]["types (semicolon-separated, see guidelines)"]),
                           t in types(B[i]["types (semicolon-separated, see guidelines)"])) for i in ids])
        print(f"  type {t:28s} kappa={k:.3f} (n={n})")
    if len(sys.argv) < 5:
        print("\nNo adjudicated file given: precision/recall not computed.")
        return
    G = read(sys.argv[4])
    ids = [i for i in ids if i in G and yn(G[i]["has_ellipsis (yes/no/unsure)"]) is not None]
    for src in sorted({key[i]["source"].split("-")[0] for i in ids}):
        sub = [i for i in ids if key[i]["source"].startswith(src)]
        print(f"\n== source {src} (n={len(sub)})")
        for t in sorted({t for i in sub for t in types(G[i]["types (semicolon-separated, see guidelines)"])} |
                        {t for i in sub for t in types(key[i]["detector_types"])}):
            gold = [t in types(G[i]["types (semicolon-separated, see guidelines)"]) for i in sub]
            for name, col in (("detector", "detector_types"), ("treebank", "treebank_types")):
                pred = [t in types(key[i][col]) for i in sub]
                if not any(pred) and not any(gold):
                    continue
                tp, fp, fn, P, R, F, ciP, ciR = prf(gold, pred)
                print(f"  {t:28s} {name:9s} TP={tp:3d} FP={fp:3d} FN={fn:3d}  P={P:.2f} [{ciP[0]:.2f},{ciP[1]:.2f}]"
                      f"  R={R:.2f} [{ciR[0]:.2f},{ciR[1]:.2f}]  F1={F:.2f}")
    print("\nNote: the sample is stratified; sample-level recall over-represents positives. Weight by the stratum "
          "sampling fractions in sample_key.csv before reporting population-level recall.")


if __name__ == "__main__":
    main()
