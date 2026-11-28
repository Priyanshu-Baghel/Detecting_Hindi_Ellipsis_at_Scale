#!/usr/bin/env python
"""Tables for the revision: detector-vs-treebank agreement (P/R/F1), error taxonomy, overlap facts.
Inputs: tables/exp2b_agreement.csv, tables/exp2c_error_taxonomy.json, data/indic_types.csv, tables/hdtb_prodrop_person.txt
Output: tables/tab_agreement.tex, tables/tab_error_taxonomy.tex, tables/numbers3.tex"""
import ast, json, os
import pandas as pd
import sys
sys.path.insert(0, os.path.dirname(__file__))
from hindi_ellipsis.analysis.stats import wilson_ci

T, D = "tables", "data"
SHORT = {"PRO_DROP_SUBJECT": "Subject omission", "CONJ_REDUCTION": "Conjunction reduction", "NP_ELLIPSIS": "NP ellipsis",
         "NULL_OBJECT": "Null object", "IMPERATIVE_NULL_SUBJECT": "Imperative null subject"}
macros = {}
ag = pd.read_csv(os.path.join(T, "exp2b_agreement.csv")).set_index("type")
lines = []
for t in ["PRO_DROP_SUBJECT", "CONJ_REDUCTION", "NP_ELLIPSIS", "NULL_OBJECT", "IMPERATIVE_NULL_SUBJECT"]:
    r = ag.loc[t]; tp, ref, det = int(r.tp), int(r.tree_pos), int(r.heur_pos)
    P = tp / det if det else 0; R = tp / ref if ref else 0; F = 2 * P * R / (P + R) if P + R else 0
    plo, phi = wilson_ci(tp, det); rlo, rhi = wilson_ci(tp, ref)
    lines.append(f"{SHORT[t]} & {ref} & {det} & {tp} & {P:.3f} [{plo:.2f}, {phi:.2f}] & {R:.3f} [{rlo:.2f}, {rhi:.2f}] & {F:.3f} \\\\")
    k = t.replace("_", "").title()
    macros[f"AgrTP{k}"] = str(tp); macros[f"AgrRef{k}"] = str(ref); macros[f"AgrDet{k}"] = str(det)
    macros[f"AgrR{k}"] = f"{100 * R:.1f}"; macros[f"AgrP{k}"] = f"{100 * P:.1f}"
open(os.path.join(T, "tab_agreement.tex"), "w").write("\n".join([
    r"\begin{tabular}{@{}lrrrlll@{}}", r"\toprule",
    r"Type & treebank-derived & detector & both & P [95\% CI] & R [95\% CI] & F1 \\", r"\midrule", *lines,
    r"\bottomrule", r"\end{tabular}"]) + "\n")

tx = json.load(open(os.path.join(T, "exp2c_error_taxonomy.json"), encoding="utf-8"))
c = tx["false_detections_by_cause"]; sub = tx["subtypes_by_cause"]
tot = sum(c.values()); macros["ErrTotal"] = str(tot)
def s(cause, keys):  # subtype counts as text
    return ", ".join(f"{lab} {sub[cause].get(k, 0)}" for k, lab in keys if sub[cause].get(k, 0))
person = ast.literal_eval(open(os.path.join(T, "hdtb_prodrop_person.txt")).read())
fn_noagr = person["unmarked"] + person["3"]
rows = [
 ("Morphological ambiguity", "ending shared with a 3rd-person form", c["morphological ambiguity"],
  r"\hi{होगी} `will be' (3SG)", s("morphological ambiguity", [("PRO_DROP_SUBJECT/2fam_discourse", "2nd-person"), ("PRO_DROP_SUBJECT/1sg_shared_antecedent", "1st-person")])),
 ("Lexical ambiguity", "homograph of a noun, adjective, numeral or name", c["lexical ambiguity"],
  r"\hi{गेहूं}, \hi{सहयोगी}, \hi{दो} `two'", s("lexical ambiguity", [("PRO_DROP_SUBJECT/2fam_discourse", "2nd-person"), ("PRO_DROP_SUBJECT/1sg_discourse", "1st-person"),
   ("IMPERATIVE_NULL_SUBJECT/familiar_तुम", r"imp.\ \hi{तुम}"), ("IMPERATIVE_NULL_SUBJECT/honorific_आप", r"imp.\ \hi{आप}")])),
 ("Verb recognition", "verb not in the rule lexicon", c["tokenisation/verb recognition: clause has a verb"],
  r"\hi{की} `did' read as genitive", "copula omission"),
 ("Structural: overt head", r"\hi{वाला} phrase modifies a following noun", c["structural ambiguity: modifier has an overt head noun"],
  r"\hi{होने वाली} + noun", r"NP ellipsis"),
 ("Structural: complex predicate", "noun of an N+V predicate taken as absent object", c["structural ambiguity: complex predicate (N+V)"],
  r"\hi{इनकार किया}", "null object"),
 ("Structural: scrambling", "object precedes the ergative subject (OSV)", c["structural ambiguity: scrambled object (OSV)"],
  r"\hi{रोटी उसने खा ली}", "null object"),
 ("Segmentation / chunking", "object chunk or ergative clause missed", c["segmentation/chunking: overt object missed"] + c["segmentation/chunking: no gold ergative clause"],
  "", "null object"),
]
L = [f"{a} & {b} & {n} & {e} & {d} \\\\" for a, b, n, e, d in rows]
macros.update({"ErrMorph": str(c["morphological ambiguity"]), "ErrLex": str(c["lexical ambiguity"]),
               "ErrVerb": str(c["tokenisation/verb recognition: clause has a verb"]),
               "ErrHead": str(c["structural ambiguity: modifier has an overt head noun"]),
               "ErrCP": str(c["structural ambiguity: complex predicate (N+V)"]),
               "ErrOSV": str(c["structural ambiguity: scrambled object (OSV)"]),
               "ErrSeg": str(c["segmentation/chunking: overt object missed"] + c["segmentation/chunking: no gold ergative clause"]),
               "FNNoAgr": str(fn_noagr), "FNTotal": str(sum(person.values()))})
open(os.path.join(T, "tab_error_taxonomy.tex"), "w", encoding="utf-8").write("\n".join([
    r"\begin{tabular}{@{}L{2.35cm}L{3.3cm}rL{2.4cm}L{2.5cm}@{}}", r"\toprule",
    r"Cause & Mechanism & FP & Typical trigger & Affected rules \\", r"\midrule", *L, r"\midrule",
    f"Discourse-dependent identification & reference subject omission on verbs without 1st/2nd person & ({fn_noagr} FN) & "
    r"\hi{कर दी}, \hi{बने} & all agreement-based subject rules \\",
    r"\bottomrule", r"\end{tabular}"]) + "\n")

ty = pd.read_csv(os.path.join(D, "indic_types.csv"))
summ = json.load(open(os.path.join(D, "indic_summary.json")))
sum_types = int(ty["sentences"].astype(int).sum())
macros["IndicTypeSentSumM"] = f"{sum_types / 1e6:.2f}"; macros["IndicEllMtwo"] = f"{summ['n_ellipsis'] / 1e6:.2f}"
with open(os.path.join(T, "numbers3.tex"), "w") as f:
    for k, v in macros.items():
        f.write(f"\\providecommand{{\\{k}}}{{{v}}}\n")
print(macros)

# ---- Experiment 1b: automatic annotator (log of the training run, data/annotator_train.log) ----
import ast as _ast, re as _re
log = open(os.path.join(D, "annotator_train.log"), encoding="utf-8").read()
ep = [(int(e), _ast.literal_eval(d), int(t)) for e, d, t in _re.findall(r"epoch (\d+): dev (\{.*?\}) \((\d+)s\)", log)]
test = _ast.literal_eval(_re.search(r"test: (\{.*?\})", log).group(1))
best = max(ep, key=lambda x: x[1]["LAS"] + x[1]["UPOS"])        # selection criterion used by the trainer
cols = ["UPOS", "UFeats", "Lemma", "UAS", "LAS"]
rows = [f"dev, epoch 1 & " + " & ".join(f"{ep[0][1][c]:.2f}" for c in cols) + r" \\",
        f"dev, epoch {best[0]} (selected) & " + " & ".join(f"{best[1][c]:.2f}" for c in cols) + r" \\",
        r"\textbf{test} & " + " & ".join(f"\\textbf{{{test[c]:.2f}}}" for c in cols) + r" \\"]
open(os.path.join(T, "tab_annotator_v3.tex"), "w").write("\n".join([
    r"\begin{tabular}{@{}lrrrrr@{}}", r"\toprule", r"Split & UPOS & UFeats & Lemma & UAS & LAS \\", r"\midrule", *rows,
    r"\bottomrule", r"\end{tabular}"]) + "\n")
hours = sum(t for _, _, t in ep) / 3600
am = {"AnnTestUPOS": f"{test['UPOS']:.2f}", "AnnTestUFeats": f"{test['UFeats']:.2f}", "AnnTestLemma": f"{test['Lemma']:.2f}",
      "AnnTestUAS": f"{test['UAS']:.2f}", "AnnTestLAS": f"{test['LAS']:.2f}", "AnnTestTokens": f"{test['tokens']:,}",
      "AnnDevTokens": f"{ep[0][1]['tokens']:,}", "AnnHours": f"{hours:.1f}", "AnnEpochs": str(len(ep)),
      "AnnBestEpoch": str(best[0]), "AnnDevLASFirst": f"{ep[0][1]['LAS']:.2f}", "AnnDevLASBest": f"{best[1]['LAS']:.2f}",
      "AnnDevLASGainLast": f"{ep[-1][1]['LAS'] - ep[-2][1]['LAS']:.2f}", "AnnLASErr": f"{100 - test['LAS']:.1f}",
      "AnnFeatsErr": f"{100 - test['UFeats']:.1f}"}
with open(os.path.join(T, "numbers3.tex"), "a") as f:
    for k, v in am.items():
        f.write(f"\\providecommand{{\\{k}}}{{{v}}}\n")
print(am)
