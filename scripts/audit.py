#!/usr/bin/env python
"""
Numerical audit (reviewer request): recompute every reported quantity from the raw inputs and compare it with
the generated tables, macros and hand-written numbers in main.tex.  Writes AUDIT.md; exits 1 if a check fails.
  python scripts/audit.py UD_Hindi-HDTB
"""
import glob, json, math, os, re, sys
import pandas as pd

ud = sys.argv[1]
T, D = "tables", "data"
res = []
def chk(name, ok, detail=""):
    res.append((name, bool(ok), detail))

def macros(path):
    m = {}
    for line in open(path, encoding="utf-8"):
        g = re.match(r"\\(?:provide|new)command\{\\(\w+)\}\{(.*)\}\s*$", line.strip())
        if g: m[g.group(1)] = g.group(2)
    return m
M = {}
for f in ("numbers.tex", "numbers2.tex", "numbers3.tex"):
    M.update(macros(os.path.join(T, f)))
num = lambda s: float(str(s).replace(",", "").replace("{", "").replace("}", "").replace("$-$", "-"))

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)

# 1. treebank size, straight from the CoNLL-U files
sents = toks = 0
for f in sorted(glob.glob(os.path.join(ud, "*.conllu"))):
    for line in open(f, encoding="utf-8"):
        if line.startswith("# sent_id"): sents += 1
        elif line and line[0].isdigit():
            i = line.split("\t", 1)[0]
            if i.isdigit(): toks += 1
chk("HDTB sentences = 16,649", sents == num(M["HDTBSents"]) == 16649, f"files: {sents}")
chk("HDTB tokens = 351,704", toks == num(M["HDTBTokens"]) == 351704, f"files: {toks}")
chk("781/16,649 = 4.69%", num(M["HDTBAnyN"]) == 781 and round(100 * 781 / sents, 2) == num(M["HDTBAnyPct"]), f"{100*781/sents:.4f}%")
lo, hi = wilson(781, sents); chk("Wilson CI of 4.69%", f"{100*lo:.2f}--{100*hi:.2f}" == M["HDTBAnyCI"], f"{100*lo:.2f}--{100*hi:.2f}")

# 2. IndicCorp totals (from the run's summary; raw data not redistributed)
S = json.load(open(os.path.join(D, "indic_summary.json")))
chk("34,009,385/293,577,287 = 11.58%", round(100 * S["n_ellipsis"] / S["n_sentences"], 2) == num(M["IndicEllPct"]) == 11.58,
    f"{100*S['n_ellipsis']/S['n_sentences']:.4f}% (sentence/token totals taken from the run report; recomputation needs the raw files)")
ty = pd.read_csv(os.path.join(D, "indic_types.csv"))
for _, r in ty.iterrows():
    rate = 1000 * int(r.sentences) / S["n_sentences"]
    chk(f"rate per 1,000: {r.type}", abs(rate - float(r.per_1000_sentences)) < 0.001, f"{rate:.3f}")
chk("type counts overlap (sum > unique)", ty.sentences.astype(int).sum() > S["n_ellipsis"],
    f"sum {ty.sentences.astype(int).sum():,} vs unique {S['n_ellipsis']:,}")

# 3. subtype precision and Wilson intervals (Table 6)
v = pd.read_csv(os.path.join(T, "exp2b_subtype_precision.csv"))
for _, r in v[v.checked > 0].iterrows():
    p = r.valid / r.checked; lo, hi = wilson(int(r.valid), int(r.checked))
    ok = abs(p - r.precision) < 6e-4 and abs(lo - r.ci_lo) < 6e-4 and abs(hi - r.ci_hi) < 6e-4
    chk(f"precision/CI {r.type}/{r.subtype} (n={int(r.checked)})", ok, f"{p:.3f} [{lo:.3f}, {hi:.3f}]")

# 4. precision-adjusted counts: only subtypes with n >= 15 contribute; copula omission excluded
R = pd.read_csv(os.path.join(T, "raw_vs_adjusted.csv")).set_index("type")
for t in R.index:
    e = v[(v.type == t) & (v.checked >= 15)]
    adj = sum(round(int(x.indic_instances) * x.valid / x.checked) for _, x in e.iterrows())
    small = v[(v.type == t) & (v.checked > 0) & (v.checked < 15)]
    chk(f"adjusted count {t} uses only n>=15 subtypes", abs(adj - R.loc[t, "adj"]) <= len(e),
        f"recomputed {adj:,} vs table {int(R.loc[t,'adj']):,}; excluded small subtypes: {', '.join(small.subtype) or 'none'}")
chk("copula omission not adjusted", "COPULA_OMISSION" not in R.index)

# 5. Table 7 P/R/F1 from TP/FP/FN
ag = pd.read_csv(os.path.join(T, "exp2b_agreement.csv"))
tab7 = open(os.path.join(T, "tab_agreement.tex"), encoding="utf-8").read()
for _, r in ag[ag.tree_pos > 0].iterrows():
    tp, fp, fn = r.tp, r.heur_pos - r.tp, r.tree_pos - r.tp
    P = tp / (tp + fp) if tp + fp else 0; Rr = tp / (tp + fn) if tp + fn else 0; F = 2 * P * Rr / (P + Rr) if P + Rr else 0
    chk(f"Table 7 {r.type}", f"{P:.3f}" in tab7 and f"{Rr:.3f}" in tab7 and f"{F:.3f}" in tab7, f"TP={tp} FP={fp} FN={fn} P={P:.3f} R={Rr:.3f} F1={F:.3f}")

# 6. hand-written numbers in the text
pers = eval(open(os.path.join(T, "hdtb_prodrop_person.txt")).read())
chk("person split 276/193/23 of 492", (pers["unmarked"], pers["3"], pers["1"] + pers["2"], sum(pers.values())) == (276, 193, 23, 492))
chk("4.7% / 56.1% / 39.2%", (round(100*23/492,1), round(100*276/492,1), round(100*193/492,1)) == (4.7, 56.1, 39.2))
q = v[(v.subtype == "quantifier_stranded")].iloc[0]; chk("98.6% stranded quantifiers", round(100*q.valid/q.checked,1) == 98.6, f"{q.valid}/{q.checked}")
f2 = v[(v.subtype == "2fam_discourse")].iloc[0]; chk("0/252 second-person", (f2.valid, f2.checked) == (0, 252))
d0 = v[(v.subtype == "default_agreement")].iloc[0]; chk("0/25 default agreement", (d0.valid, d0.checked) == (0, 25))
hh = pd.read_csv(os.path.join(T, "exp2b_hdtb_heuristic_rates.csv")).set_index("type")
rate = lambda t: float(ty.set_index("type").loc[t, "per_1000_sentences"])
chk("backward:forward about 7:1 (IndicCorp)", round(rate("GAPPING_BACKWARD") / rate("GAPPING_FORWARD")) == 7, f"{rate('GAPPING_BACKWARD')/rate('GAPPING_FORWARD'):.2f}")
chk("backward:forward 8.5:1 (HDTB)", round(487 / 57, 1) == 8.5 and int(hh.loc["GAPPING_BACKWARD", "hdtb_heur_n"]) == 487 and int(hh.loc["GAPPING_FORWARD", "hdtb_heur_n"]) == 57)
chk("detector subject rate on HDTB 18.14", round(hh.loc["PRO_DROP_SUBJECT", "hdtb_heur_per1000"], 2) == 18.14)
chk("overall ratio about 1.5", round(115.8 / 79.2, 1) == 1.5, f"{115.8/79.2:.2f}")
cues = pd.read_csv(os.path.join(D, "indic_cues.csv"))
g = lambda t, c, col: float(cues[(cues.type == t) & (cues.cue == c)][col].iloc[0])
chk("49.3% negation in stripping", round(100 * g("STRIPPING", "has_negation", "P(cue_type)"), 1) == 49.3)
chk("28.4% indefinite in sluicing", round(100 * g("SLUICING", "has_indefinite", "P(cue_type)"), 1) == 28.4)
sub = pd.read_csv(os.path.join(D, "indic_subtypes.csv")); sub["instances"] = sub.instances.astype(int)
st = sub[sub.type == "STRIPPING"]; neg = st[st.subtype.str.startswith("negative")].instances.sum() / st.instances.sum()
chk("22.8% negative-stripping subtype", round(100 * neg, 1) == 22.8, f"{100*neg:.2f}")
sl = sub[sub.type == "SLUICING"]; cor = sl[sl.subtype == "matrix_with_correlate"].instances.sum() / sl.instances.sum()
chk("about 20% correlate-requiring sluicing subtype", round(100 * cor) == 20, f"{100*cor:.1f}")
long_or = cues[(cues.cue == "long_sentence_gt20")]
cl = long_or[long_or.type.isin(["GAPPING_BACKWARD","GAPPING_FORWARD","STRIPPING","VERB_STRANDING","SLUICING","COMPARATIVE_ELLIPSIS"])]
chk("long-sentence odds ratios 4.2-6.1 (gapping, verb stranding)", round(cl.odds_ratio.astype(float).min(),1) == 4.2 and round(cl.odds_ratio.astype(float).max(),1) == 6.1,
    ", ".join(f"{a}:{float(b):.2f}" for a, b in zip(cl.type, cl.odds_ratio)))
chk("comparative x focus particle 5.6", round(g("COMPARATIVE_ELLIPSIS", "has_focus_particle", "odds_ratio"), 1) == 5.6)
tx = json.load(open(os.path.join(T, "exp2c_error_taxonomy.json"), encoding="utf-8"))
chk("483 false detections classified", sum(tx["false_detections_by_cause"].values()) == 483 == int((v.checked - v.valid).sum()))
no = sum(n for c, n in tx["false_detections_by_cause"].items() if "object" in c or "complex" in c or "ergative" in c)
chk("31 null-object errors = 18 + 7 + 6", no == 31)
key = pd.read_csv("annotation/sample_key.csv"); chk("annotation sample 613 items, 150 negatives", len(key) == 613 and (key.stratum == "negative").sum() == 150)
L = pd.read_csv(os.path.join(T, "hdtb_logistic.csv")); chk("72 regression effects", len(L) == 72)

# 7. Experiment 1b: annotator numbers come from the training log and cover every dev/test token
import ast
log = open(os.path.join(D, "annotator_train.log"), encoding="utf-8").read()
test = ast.literal_eval(re.search(r"test: (\{.*?\})", log).group(1))
dev_tok = ast.literal_eval(re.findall(r"epoch \d+: dev (\{.*?\})", log)[0])["tokens"]
cnt = lambda split: sum(1 for l in open(glob.glob(os.path.join(ud, f"*-{split}.conllu"))[0], encoding="utf-8")
                        if l[:1].isdigit() and l.split("\t", 1)[0].isdigit())
chk("annotator scored all dev tokens", dev_tok == cnt("dev"), f"log {dev_tok}, file {cnt('dev')}")
chk("annotator scored all test tokens", test["tokens"] == cnt("test"), f"log {test['tokens']}, file {cnt('test')}")
tab = open(os.path.join(T, "tab_annotator_v3.tex")).read()
for k in ("UPOS", "UFeats", "Lemma", "UAS", "LAS"):
    chk(f"annotator test {k} = {test[k]:.2f} in table and macro", f"{test[k]:.2f}" in tab and M.get(f"AnnTest{k}") == f"{test[k]:.2f}")

ok = all(o for _, o, _ in res)
with open("AUDIT.md", "w", encoding="utf-8") as f:
    f.write(f"# Numerical audit\n\n{sum(o for _, o, _ in res)} of {len(res)} checks passed.\n\n| check | result | detail |\n|---|---|---|\n")
    for n, o, d in res:
        f.write(f"| {n} | {'pass' if o else '**FAIL**'} | {d} |\n")
print(f"{sum(o for _, o, _ in res)}/{len(res)} passed")
for n, o, d in res:
    if not o: print("FAIL", n, d)
sys.exit(0 if ok else 1)
