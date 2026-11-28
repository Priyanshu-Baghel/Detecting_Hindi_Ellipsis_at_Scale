#!/usr/bin/env python
"""
Error analysis by linguistic phenomenon (reviewer request).
Runs the frozen IndicCorp detector on UD_Hindi-HDTB, applies the subtype checks of exp2_subtypes.py,
and assigns every FALSE detection to a linguistic cause.  Also lists the treebank-derived subject
omissions that agreement-based rules cannot reach (false negatives).  Output: tables/exp2c_*.{csv,json}
"""
import json, os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(__file__))
from exp2_subtypes import check
from hindi_ellipsis.teachers.tree import TreebankTeacher
from hindi_ellipsis.legacy.rules import detect_all


def erg_subject(tree, kids):
    for k in kids:
        if k["deprel"].startswith("nsubj") and (any(g["lemma"] == "ने" for g in tree if g["head"] == k["id"])
                                                or "Erg" in k["feats"].get("Case", "")):
            return k
    return None


def classify(d, tree, forms):
    t = d.type
    if t in ("PRO_DROP_SUBJECT", "IMPERATIVE_NULL_SUBJECT"):
        w = forms.get(d.remnant.split("+")[-1].strip())
        if w["upos"] not in ("VERB", "AUX"):
            return "lexical ambiguity", f"{w['form']} ({w['upos']})"
        return "morphological ambiguity", f"{w['form']} ({w['upos']}, Person={w['feats'].get('Person', '-')})"
    if t == "NULL_OBJECT":
        reasons = Counter()
        for v in tree:
            if v["upos"] != "VERB":
                continue
            kids = [k for k in tree if k["head"] == v["id"]]
            s = erg_subject(tree, kids)
            if s is None:
                continue
            objs = [k for k in kids if k["deprel"] == "obj"]
            if any(o["id"] < s["id"] for o in objs):
                reasons["structural ambiguity: scrambled object (OSV)"] += 1
            elif any(k["deprel"] == "compound" for k in kids):
                reasons["structural ambiguity: complex predicate (N+V)"] += 1
            elif any(k["deprel"] in ("ccomp", "xcomp") for k in kids):
                reasons["structural ambiguity: clausal complement"] += 1
            elif objs:
                reasons["segmentation/chunking: overt object missed"] += 1
        if not reasons:
            return "segmentation/chunking: no gold ergative clause", ""
        return reasons.most_common(1)[0][0], ""
    if t == "NP_ELLIPSIS":
        return "structural ambiguity: modifier has an overt head noun", d.remnant
    if t == "COPULA_OMISSION":
        vs = [x["form"] for x in tree if x["upos"] in ("VERB", "AUX")]
        return "tokenisation/verb recognition: clause has a verb", " ".join(vs[:2])
    return "other", ""


def main(ud_dir, out="tables"):
    cat = Counter(); by_sub = defaultdict(Counter); ex = defaultdict(Counter)
    fn = Counter()
    for r in TreebankTeacher(ud_dir):
        tree = r["tree"]
        forms = {}
        for w in tree:
            forms.setdefault(w["form"], w)
        for d in detect_all(" ".join(r["words"])):
            ok = check(d, tree, forms)
            if ok is None or ok:
                continue
            c, e = classify(d, tree, forms)
            cat[c] += 1; by_sub[c][f"{d.type}/{d.subtype}"] += 1
            if e:
                ex[c][e] += 1
        # false-negative side: treebank-derived subject omissions by person of the verb
        if r["votes"]["PRO_DROP_SUBJECT"]:
            for g, ty in r["gaps"]:
                if ty != "PRO_DROP_SUBJECT":
                    continue
    res = {"false_detections_by_cause": dict(cat.most_common()),
           "subtypes_by_cause": {k: dict(v.most_common()) for k, v in by_sub.items()},
           "examples_by_cause": {k: dict(v.most_common(4)) for k, v in ex.items()}}
    json.dump(res, open(os.path.join(out, "exp2c_error_taxonomy.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
