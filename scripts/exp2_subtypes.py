#!/usr/bin/env python
"""
Experiment 2b (subtype level): gold-feature validation of every heuristic subtype on UD_Hindi-HDTB,
and validation-adjusted IndicCorp estimates (instances x precision) where a check is possible.

Gold checks (all read from the human-annotated tree):
  PRO_DROP / IMPERATIVE  trigger word is a VERB/AUX with Person=1|2 (or Mood=Imp / Polite=Form)
  NP_ELLIPSIS            वाला: the participle/modifier before वाला heads an argument (nsubj/obj/obl/iobj/nmod)
                         rather than modifying a noun (acl/amod); quantifier/adjective: it is not a
                         det/nummod/amod of a following noun
  NULL_OBJECT            some VERB with an ergative subject has no obj/ccomp/xcomp/iobj/compound
  COPULA_OMISSION        the gold sentence contains no VERB/AUX
Coordination-based types (gapping, stripping, verb stranding, conjunction reduction) cannot be checked
against UD_Hindi-HDTB, which encodes no orphan relations or empty nodes.
"""
import json
import os
from collections import Counter, defaultdict

import pandas as pd

from hindi_ellipsis.teachers.tree import TreebankTeacher
from hindi_ellipsis.legacy.rules import detect_all
from hindi_ellipsis.analysis.stats import wilson_ci

ARG = {"nsubj", "obj", "obl", "iobj", "nmod", "nsubj:pass"}


def check(d, tree, forms):
    t = d.type
    if t in ("PRO_DROP_SUBJECT", "IMPERATIVE_NULL_SUBJECT"):
        w = forms.get(d.remnant.split("+")[-1].strip())
        if w is None:
            return None
        if w["upos"] not in ("VERB", "AUX"):
            return False
        f = w["feats"]
        if t == "PRO_DROP_SUBJECT":
            return f.get("Person") in ("1", "2")
        return f.get("Mood") == "Imp" or f.get("Polite") == "Form" or f.get("Person") == "2"
    if t == "NP_ELLIPSIS":
        rem = d.remnant.replace("∅[N]", "").split()
        if not rem:
            return None
        if d.subtype.startswith("वाला"):
            vala = next((x for x in tree if x["form"] == rem[-1]), None)
            if vala is None:
                return None
            idx = tree.index(vala)
            if idx == 0:
                return None
            prev = tree[idx - 1]
            head = next((x for x in tree if x["id"] == prev["head"]), None)
            return prev["deprel"] in ARG or (head is not None and head["upos"] not in ("NOUN", "PROPN"))
        w = forms.get(rem[0])
        if w is None:
            return None
        head = next((x for x in tree if x["id"] == w["head"]), None)
        return not (w["deprel"] in ("det", "nummod", "amod") and head is not None and head["upos"] in ("NOUN", "PROPN"))
    if t == "NULL_OBJECT":
        for v in tree:
            if v["upos"] != "VERB":
                continue
            kids = [k for k in tree if k["head"] == v["id"]]
            erg = any(k["deprel"].startswith("nsubj") and
                      (any(g["lemma"] == "ने" for g in tree if g["head"] == k["id"]) or "Erg" in k["feats"].get("Case", ""))
                      for k in kids)
            if erg and not {k["deprel"] for k in kids} & {"obj", "ccomp", "xcomp", "iobj", "compound"}:
                return True
        return False
    if t == "COPULA_OMISSION":
        return not any(x["upos"] in ("VERB", "AUX") for x in tree)
    return None


def main(ud_dir, data="data", out="tables"):
    rows = list(TreebankTeacher(ud_dir))
    st = defaultdict(Counter)
    errs = defaultdict(Counter)
    for r in rows:
        tree = r["tree"]
        forms = {}
        for w in tree:
            forms.setdefault(w["form"], w)
        for d in detect_all(" ".join(r["words"])):
            key = (d.type, d.subtype)
            st[key]["n"] += 1
            ok = check(d, tree, forms)
            if ok is None:
                continue
            st[key]["checked"] += 1
            st[key]["valid"] += bool(ok)
            if not ok and d.type == "PRO_DROP_SUBJECT":
                w = forms.get(d.remnant.split("+")[-1].strip())
                errs[d.subtype][f"{w['form']} ({w['upos']}, Person={w['feats'].get('Person', '-')})"] += 1
    sub = pd.read_csv(os.path.join(data, "indic_subtypes.csv"))
    sub["instances"] = sub["instances"].astype(int)
    rec = []
    for (t, s), c in sorted(st.items()):
        chk, val = c["checked"], c["valid"]
        prec = val / chk if chk else None
        lo, hi = wilson_ci(val, chk) if chk else (None, None)
        ic = sub[(sub.type == t) & (sub.subtype == s)]["instances"]
        ic = int(ic.iloc[0]) if len(ic) else None
        adj = round(ic * prec) if (ic is not None and prec is not None and chk >= 15) else None
        rec.append({"type": t, "subtype": s, "hdtb_hits": c["n"], "checked": chk, "valid": val,
                    "precision": round(prec, 3) if prec is not None else None,
                    "ci_lo": round(lo, 3) if lo is not None else None, "ci_hi": round(hi, 3) if hi is not None else None,
                    "indic_instances": ic, "indic_adjusted": adj,
                    "indic_adj_lo": round(ic * lo) if adj is not None else None,
                    "indic_adj_hi": round(ic * hi) if adj is not None else None})
    df = pd.DataFrame(rec)
    df.to_csv(os.path.join(out, "exp2b_subtype_precision.csv"), index=False)
    json.dump({k: dict(v.most_common(8)) for k, v in errs.items()},
              open(os.path.join(out, "exp2b_prodrop_errors.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    pd.set_option("display.width", 250)
    print(df.to_string(index=False))
    print(json.dumps({k: dict(v.most_common(6)) for k, v in errs.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    import sys
    main(sys.argv[1])
