#!/usr/bin/env python
"""Tables + number macros for the IndicCorp / validation parts (Experiment 2). XeLaTeX (Devanagari via \\hi{})."""
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from make_tables import translit

D, T = "data", "tables"
SHORT = {"PRO_DROP_SUBJECT": "Pro-drop subject", "IMPERATIVE_NULL_SUBJECT": "Imperative null subject",
         "NULL_OBJECT": "Null object", "CONJ_REDUCTION": "Conjunction reduction", "GAPPING_FORWARD": "Gapping (forward)",
         "GAPPING_BACKWARD": "Gapping (backward)", "STRIPPING": "Stripping", "VERB_STRANDING": "Verb stranding",
         "SLUICING": "Sluicing", "COMPARATIVE_ELLIPSIS": "Comparative", "NP_ELLIPSIS": "NP ellipsis",
         "COPULA_OMISSION": "Copula omission", "FRAGMENT_ANSWER": "Fragment answer"}
FAM = {"ARGUMENT": "A", "CLAUSAL": "C", "NOMINAL": "N", "DISCOURSE": "D"}


def n(x, d=0):
    return f"{x:,.{d}f}".replace(",", "{,}")


def sub_tex(s):
    """subtype id -> readable LaTeX with Devanagari"""
    out = []
    for part in s.split("_"):
        out.append(f"\\hi{{{part}}}" if any("ऀ" <= c <= "ॿ" for c in part) else part)
    return " ".join(out)


def write(name, body):
    open(os.path.join(T, name + ".tex"), "w", encoding="utf-8").write(body + "\n")
    print("wrote", name)


macros = {}
S = json.load(open(os.path.join(D, "indic_summary.json")))
types = pd.read_csv(os.path.join(D, "indic_types.csv"))
for c in ("sentences", "instances", "per_1000_sentences", "mean_confidence", "share_of_ellipsis_sentences"):
    types[c] = types[c].astype(float)
sub = pd.read_csv(os.path.join(D, "indic_subtypes.csv")); sub["instances"] = sub["instances"].astype(int)
hh = pd.read_csv(os.path.join(T, "exp2b_hdtb_heuristic_rates.csv")).set_index("type")
val = pd.read_csv(os.path.join(T, "exp2b_subtype_precision.csv"))
trig = json.load(open(os.path.join(T, "exp2b_triggers.json"), encoding="utf-8"))
err = json.load(open(os.path.join(T, "exp2b_prodrop_errors.json"), encoding="utf-8"))
radj = pd.read_csv(os.path.join(T, "raw_vs_adjusted.csv")).set_index("type")

macros.update({"IndicSents": n(S["n_sentences"]), "IndicSentsM": f"{S['n_sentences'] / 1e6:.1f}",
               "IndicTokens": n(S["n_tokens"]), "IndicTokensB": f"{S['n_tokens'] / 1e9:.2f}",
               "IndicEll": n(S["n_ellipsis"]), "IndicEllM": f"{S['n_ellipsis'] / 1e6:.1f}",
               "IndicEllPct": f"{S['ellipsis_pct']:.2f}", "IndicLenEll": f"{S['len_ellipsis']:.2f}",
               "IndicLenNo": f"{S['len_no_ellipsis']:.2f}"})
for f, v in S["families"].items():
    macros["IndicFam" + f.title()] = f"{v / 1e6:.2f}"
for _, r in types.iterrows():
    key = r["type"].replace("_", "").title()
    macros["IndicRate" + key] = f"{r['per_1000_sentences']:.2f}"
    macros["IndicConf" + key] = f"{r['mean_confidence']:.2f}"
    macros["IndicInstM" + key] = f"{r['instances'] / 1e6:.2f}"        # instances (one sentence may hold several)
    macros["IndicSentM" + key] = f"{r['sentences'] / 1e6:.2f}"        # sentences with >= 1 instance (Table 6)
for _, r in sub.iterrows():
    key = (r["type"] + r["subtype"]).replace("_", "")
    key = "".join(ch for ch in key.title() if ch.isascii() and ch.isalpha())
    macros["IndicSub" + key] = f"{r['instances'] / 1e6:.2f}"
for ty, r in radj.iterrows():
    key = ty.replace("_", "").title()
    macros["AdjM" + key] = f"{r['adj'] / 1e6:.2f}"
    macros["AdjLoM" + key] = f"{r['lo'] / 1e6:.2f}"
    macros["AdjHiM" + key] = f"{r['hi'] / 1e6:.2f}"
    macros["AdjPct" + key] = f"{100 * r['adj'] / r['raw']:.1f}"
for k, v in trig["triggers"].items():
    macros["Trig" + "".join(ch for ch in k.title() if ch.isalpha())] = str(v)
macros["HDTBHeurAny"] = str(trig["any_heuristic"])
macros["HDTBHeurAnyPct"] = f"{100 * trig['any_heuristic'] / trig['n']:.2f}"
for _, r in val.iterrows():
    if r["checked"] > 0:
        key = "".join(ch for ch in (r["type"] + r["subtype"]).replace("_", "").title() if ch.isascii() and ch.isalpha())
        macros["Prec" + key] = f"{r['precision']:.2f}"
        macros["PrecN" + key] = str(int(r["checked"]))
        macros["PrecCI" + key] = f"{r['ci_lo']:.2f}--{r['ci_hi']:.2f}"

# --- Table: corpora ---
write("tab_corpora", "\n".join([
    r"\begin{tabular}{@{}lrrll@{}}", r"\toprule",
    r"Corpus & Sentences & Tokens & Annotation & Role \\", r"\midrule",
    r"\hdtb{} (UD v2) & \HDTBSents & \HDTBTokens & gold UPOS, morphology, lemma, dependencies & Exp.~1, validation \\",
    r"IndicCorp v2 Hindi & \IndicSents & \IndicTokens & none (raw web/news text) & Exp.~2 \\",
    r"\bottomrule", r"\end{tabular}"]))

# --- Table: IndicCorp candidates + same-instrument HDTB rate ---
lines = []
for _, r in types.sort_values("per_1000_sentences", ascending=False).iterrows():
    h = hh.loc[r["type"], "hdtb_heur_per1000"]
    ratio = r["per_1000_sentences"] / h if h > 0 else float("nan")
    lines.append(f"{SHORT[r['type']]} & {FAM[r['family']]} & {n(r['sentences'])} & {r['per_1000_sentences']:.2f} & "
                 f"{r['mean_confidence']:.2f} & {h:.2f} & {('--' if ratio != ratio else f'{ratio:.1f}')} \\\\")
write("tab_indic_types", "\n".join([
    r"\begin{tabular}{@{}llrrrrr@{}}", r"\toprule",
    r" & & \multicolumn{3}{c}{IndicCorp v2 Hindi} & HDTB & \\ \cmidrule(lr){3-5}",
    r"Type & Fam. & sentences & cand.\ per 1k & conf. & cand.\ per 1k & ratio \\", r"\midrule", *lines, r"\midrule",
    f"Any & & {n(S['n_ellipsis'])} & {10 * S['ellipsis_pct']:.1f} & & {1000 * trig['any_heuristic'] / trig['n']:.1f} & "
    f"{10 * S['ellipsis_pct'] / (1000 * trig['any_heuristic'] / trig['n']):.1f} \\\\",
    r"\bottomrule", r"\end{tabular}"]))

# --- Table: validation ---
lines = []
checked = val[val["checked"] > 0]
for t in sorted(checked["type"].unique()):
    rows_t = checked[checked.type == t].sort_values("precision", ascending=False)
    for _, r in rows_t.iterrows():
        adj = (f"{r['indic_adjusted'] / 1e6:.2f} [{r['indic_adj_lo'] / 1e6:.2f}, {r['indic_adj_hi'] / 1e6:.2f}]"
               if r["indic_adjusted"] == r["indic_adjusted"] and r["type"] != "COPULA_OMISSION" else "--")
        small = int(r["checked"]) < 15          # too few checks: shown in grey, never used for adjustment
        g = (lambda x: f"\\textcolor{{black!45}}{{{x}}}") if small else (lambda x: x)
        lines.append(f"{SHORT[r['type']]} & {sub_tex(r['subtype'])} & {g(str(int(r['checked'])) + ('$^\\dagger$' if small else ''))} & "
                     f"{g(format(r['precision'], '.2f'))} & {g('[' + format(r['ci_lo'], '.2f') + ', ' + format(r['ci_hi'], '.2f') + ']')} & "
                     f"{r['indic_instances'] / 1e6:.2f} & {adj} \\\\")
    # IndicCorp subtypes of this type with no checkable HDTB detection: listed so that the rows add up to the type total
    for _, s in sub[(sub.type == t) & ~sub.subtype.isin(rows_t.subtype)].iterrows():
        lines.append(f"{SHORT[t]} & {sub_tex(s['subtype'])} & \\textcolor{{black!45}}{{0$^\\ddagger$}} & -- & -- & "
                     f"{(format(s['instances'] / 1e6, '.2f') if s['instances'] >= 5000 else '$<$0.01')} & -- \\\\")
    tr = types.set_index("type").loc[t]
    lines.append(f"\\multicolumn{{2}}{{@{{}}l}}{{\\emph{{{SHORT[t]}, all subtypes}} "
                 f"({tr['sentences'] / 1e6:.2f}M sentences)}} & & & & {tr['instances'] / 1e6:.2f} & \\\\ \\addlinespace")
write("tab_validation", "\n".join([
    r"\begin{tabular}{@{}llrrrrr@{}}", r"\toprule",
    r" & & \multicolumn{3}{c}{check against \hdtb{} features} & \multicolumn{2}{c}{IndicCorp (millions)} \\ \cmidrule(lr){3-5}\cmidrule(l){6-7}",
    r"Type & Subtype & $n$ & prec. & 95\% CI & candidates & precision-adj.\ [95\% CI] \\", r"\midrule", *lines,
    r"\bottomrule", r"\end{tabular}"]))

# --- Table: error analysis (false triggers) ---
rows = []
for stype, d in err.items():
    for k, c in list(d.items())[:4]:
        word, rest = k.split(" (", 1)
        upos, person = rest.rstrip(")").split(", ")
        rows.append((stype, word, upos, person.replace("Person=", ""), c))
lines = [f"{sub_tex(s)} & \\hi{{{w}}} & \\textit{{{translit(w)}}} & {u} & {p} & {c} \\\\" for s, w, u, p, c in rows]
write("tab_errors", "\n".join([
    r"\begin{tabular}{@{}lllccr@{}}", r"\toprule",
    r"Subtype & Trigger & & gold UPOS & Person & count \\", r"\midrule", *lines, r"\bottomrule", r"\end{tabular}"]))

# --- Table: non-definitional cue associations (IndicCorp) ---
cues = pd.read_csv(os.path.join(D, "indic_cues.csv"))
sys.path.insert(0, os.path.dirname(__file__))
DEF = {"GAPPING_BACKWARD": {"has_coordination"}, "GAPPING_FORWARD": {"has_coordination"},
       "VERB_STRANDING": {"has_coordination"}, "CONJ_REDUCTION": {"has_coordination"},
       "STRIPPING": {"has_coordination", "has_negation", "is_question"}, "COPULA_OMISSION": {"is_verbless", "has_negation"},
       "PRO_DROP_SUBJECT": {"has_1sg_agreement"}, "NP_ELLIPSIS": {"has_vala"},
       "IMPERATIVE_NULL_SUBJECT": {"has_imperative_form"}, "NULL_OBJECT": {"has_ergative_ne"},
       "SLUICING": {"has_wh", "is_question", "has_indefinite", "has_negation"},
       "FRAGMENT_ANSWER": {"is_verbless", "has_negation"}, "COMPARATIVE_ELLIPSIS": set()}
CUE = {"has_coordination": "coordination", "long_sentence_gt20": "long ($>$20 tokens)", "has_ergative_ne": "ergative \\emph{ne}",
       "has_vala": "\\emph{vālā}", "is_verbless": "verbless", "has_imperative_form": "imperative form",
       "has_negation": "negation", "has_1sg_agreement": "1sg agreement", "has_wh": "wh-word", "is_question": "question",
       "has_overt_pronoun_subj": "overt pronoun subject", "has_indefinite": "indefinite", "has_focus_particle": "focus particle"}
lines = []
for ty in types.sort_values("per_1000_sentences", ascending=False)["type"]:
    c = cues[(cues.type == ty) & (~cues.cue.isin(DEF[ty]))]
    c = c.assign(odds_ratio=c["odds_ratio"].astype(float)).sort_values("odds_ratio", ascending=False)
    cells = ", ".join(f"{CUE[r['cue']]} ({float(r['odds_ratio']):.2f})" for _, r in c.iterrows())
    lines.append(f"{SHORT[ty]} & {cells or '-- (all four strongest cues are part of the rule)'} \\\\")
write("tab_cues", "\n".join([
    r"\begin{tabular}{@{}lp{8.4cm}@{}}", r"\toprule",
    r"Type & Cues not built into the rule, among the four strongest (odds ratio; all $p<10^{-4}$) \\", r"\midrule", *lines,
    r"\bottomrule", r"\end{tabular}"]))

# --- Appendix: full subtype table ---
lines = []
vk = {(r["type"], r["subtype"]): r for _, r in val.iterrows()}
for _, r in sub.iterrows():
    v = vk.get((r["type"], r["subtype"]))
    pr = f"{v['precision']:.2f} ({int(v['checked'])})" if v is not None and v["checked"] > 0 else "--"
    lines.append(f"{SHORT[r['type']]} & {sub_tex(r['subtype'])} & {n(r['instances'])} & {pr} \\\\")
write("tab_subtypes_full", "\n".join([
    r"\begin{tabular}{@{}llrr@{}}", r"\toprule", r"Type & Subtype & IndicCorp instances & gold prec. ($n$) \\",
    r"\midrule", *lines, r"\bottomrule", r"\end{tabular}"]))

# --- Appendix: clusters ---
cl = pd.read_csv(os.path.join(D, "indic_clusters.csv"))
lines = [f"{r['cluster']} & {SHORT[r['dominant_type']]} & {n(int(r['size']))} & {float(r['type_purity']):.2f} & "
         f"{float(r['mean_len']):.1f} & \\texttt{{\\scriptsize {r['top_shape_ngrams'].replace('_', chr(92) + '_')}}} \\\\"
         for _, r in cl.iterrows()]
write("tab_clusters", "\n".join([
    r"\begin{tabular}{@{}rlrrrl@{}}", r"\toprule", r"C & Dominant type & size & purity & len. & top structural n-grams \\",
    r"\midrule", *lines, r"\bottomrule", r"\end{tabular}"]))

with open(os.path.join(T, "numbers2.tex"), "w", encoding="utf-8") as f:
    for k, v in sorted(macros.items()):
        f.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
print(len(macros), "macros")
