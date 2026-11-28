#!/usr/bin/env python
"""
Experiment 2b: validate the heuristic (morphosyntactic-cue) detector that produced the
IndicCorp results, on the human-annotated UD_Hindi-HDTB.

  1. agreement with gold-tree-derived labels for the types a tree can define
  2. trigger analysis with GOLD POS/person features (is the word that fired the rule really
     a 1st/2nd-person verb? is the "verbless" clause really verbless? ...)
  3. heuristic rates on HDTB, for a same-instrument comparison with IndicCorp

Writes tables/exp2b_*.csv and macros into tables/exp2b_numbers.tex
"""
import argparse
import json
import os
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

from hindi_ellipsis.teachers.tree import TreebankTeacher, TREE_TYPES
from hindi_ellipsis.legacy.rules import detect_all
from hindi_ellipsis.types import TYPES
from hindi_ellipsis.analysis.stats import wilson_ci


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ud_dir", required=True)
    ap.add_argument("--out", default="tables")
    a = ap.parse_args()
    rows = list(TreebankTeacher(a.ud_dir))
    n = len(rows)
    heur_cnt = Counter()
    conf = defaultdict(Counter)              # type -> tp/fp/fn/tn
    trig = Counter()                         # diagnostic counters
    trig_examples = defaultdict(list)
    for r in rows:
        sent = " ".join(r["words"])
        dets = detect_all(sent)
        htypes = {d.type for d in dets}
        for t in htypes:
            heur_cnt[t] += 1
        for t in TREE_TYPES:
            g, h = r["votes"][t], int(t in htypes)
            conf[t]["tp" if g and h else "fp" if h else "fn" if g else "tn"] += 1
        tree = r["tree"]
        forms = {}
        for w in tree:
            forms.setdefault(w["form"], w)
        has_verb = any(w["upos"] in ("VERB", "AUX") for w in tree)
        for d in dets:
            if d.type == "PRO_DROP_SUBJECT":
                trigger = d.remnant.split("+")[-1].strip()
                w = forms.get(trigger)
                if w is None:
                    trig["pro_unmatched"] += 1
                    continue
                trig["pro_total"] += 1
                isverb = w["upos"] in ("VERB", "AUX")
                person = w["feats"].get("Person")
                trig["pro_verb"] += isverb
                trig["pro_person12"] += isverb and person in ("1", "2")
                if not isverb:
                    trig[f"pro_nonverb_{w['upos']}"] += 1
                    if len(trig_examples["pro_nonverb"]) < 8:
                        trig_examples["pro_nonverb"].append(trigger)
                elif person == "3":
                    trig["pro_person3"] += 1
                    if len(trig_examples["pro_person3"]) < 8:
                        trig_examples["pro_person3"].append(trigger)
                trig["pro_tree_agree"] += r["votes"]["PRO_DROP_SUBJECT"] or r["votes"]["CONJ_REDUCTION"] \
                    or r["votes"]["IMPERATIVE_NULL_SUBJECT"]
            elif d.type == "COPULA_OMISSION":
                trig["cop_total"] += 1
                trig["cop_gold_verbless"] += not has_verb
            elif d.type == "IMPERATIVE_NULL_SUBJECT":
                trigger = d.remnant.split("+")[-1].strip()
                w = forms.get(trigger)
                if w is not None:
                    trig["imp_total"] += 1
                    trig["imp_gold_imp"] += w["feats"].get("Mood") == "Imp" or w["feats"].get("Polite") == "Form" \
                        and w["upos"] in ("VERB", "AUX")
                    trig["imp_gold_verb"] += w["upos"] in ("VERB", "AUX")
            elif d.type == "NULL_OBJECT":
                trig["nobj_total"] += 1
                trig["nobj_tree"] += r["votes"]["NULL_OBJECT"]
            elif d.type in ("GAPPING_FORWARD", "GAPPING_BACKWARD", "STRIPPING", "VERB_STRANDING", "CONJ_REDUCTION"):
                trig[f"coord_{d.type}_total"] += 1
                trig[f"coord_{d.type}_has_cconj"] += any(w["upos"] == "CCONJ" for w in tree)
            elif d.type == "NP_ELLIPSIS":
                trig["np_total"] += 1
                trig["np_tree"] += r["votes"]["NP_ELLIPSIS"]
    os.makedirs(a.out, exist_ok=True)
    # agreement table
    rows_out = []
    for t in TREE_TYPES:
        c = conf[t]
        P = c["tp"] / max(1, c["tp"] + c["fp"])
        R = c["tp"] / max(1, c["tp"] + c["fn"])
        F = 2 * P * R / max(1e-9, P + R)
        rows_out.append({"type": t, "tree_pos": c["tp"] + c["fn"], "heur_pos": c["tp"] + c["fp"], "tp": c["tp"],
                         "precision": round(P, 3), "recall": round(R, 3), "f1": round(F, 3)})
    pd.DataFrame(rows_out).to_csv(os.path.join(a.out, "exp2b_agreement.csv"), index=False)
    rates = []
    for t in TYPES:
        lo, hi = wilson_ci(heur_cnt[t], n)
        rates.append({"type": t, "hdtb_heur_n": heur_cnt[t], "hdtb_heur_per1000": round(1000 * heur_cnt[t] / n, 3),
                      "ci_lo": round(1000 * lo, 3), "ci_hi": round(1000 * hi, 3)})
    pd.DataFrame(rates).to_csv(os.path.join(a.out, "exp2b_hdtb_heuristic_rates.csv"), index=False)
    any_h = sum(1 for r in rows if detect_all(" ".join(r["words"])))
    json.dump({"triggers": dict(trig), "examples": dict(trig_examples), "n": n, "any_heuristic": any_h},
              open(os.path.join(a.out, "exp2b_triggers.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(pd.DataFrame(rows_out).to_string(index=False))
    print(json.dumps(dict(trig), indent=1, ensure_ascii=False))
    print(json.dumps(dict(trig_examples), ensure_ascii=False))
    print("any heuristic:", any_h, n)


if __name__ == "__main__":
    main()
