#!/usr/bin/env python
"""
Generate every number, table and figure of the paper from real outputs.

  * UD_Hindi-HDTB statistics are computed directly from the gold treebank.
  * Everything that needs trained models or the IndicCorp run is read from your
    output folders; if a folder/file is missing, the cell is written as \\tbd{}
    (a red [TBD] in the PDF), so nothing is ever invented.

Usage (from the paper/ folder, with hindi_ellipsis installed):

  python scripts/make_tables.py --ud_dir ../UD_Hindi-HDTB                      # treebank only
  python scripts/make_tables.py --ud_dir ../UD_Hindi-HDTB \\
      --annotator ../models/annotator --silver ../silver --detector ../models/detector \\
      --indic_results ../results --gold_eval ../results/annotation_sample_eval.csv

Then recompile main.tex.
"""
import argparse
import json
import os
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

from hindi_ellipsis.types import TYPES, FAMILY, Token, Sentence
from hindi_ellipsis.teachers.tree import TreebankTeacher, TREE_TYPES
from hindi_ellipsis.analysis.features import sentence_features, FEATURES
from hindi_ellipsis.analysis.stats import wilson_ci, logistic_effects, association

TBD = r"\tbd{}"
SHORT = {"PRO_DROP_SUBJECT": "Pro-drop subject", "IMPERATIVE_NULL_SUBJECT": "Imperative null subj.",
         "NULL_OBJECT": "Null object", "CONJ_REDUCTION": "Conjunction reduction",
         "GAPPING_FORWARD": "Gapping (forward)", "GAPPING_BACKWARD": "Gapping (backward)",
         "STRIPPING": "Stripping", "VERB_STRANDING": "Verb stranding", "SLUICING": "Sluicing",
         "COMPARATIVE_ELLIPSIS": "Comparative", "NP_ELLIPSIS": "NP ellipsis",
         "COPULA_OMISSION": "Copula omission", "FRAGMENT_ANSWER": "Fragment answer", "ANY_ELLIPSIS": "Any ellipsis"}
FEAT_TEX = {f: f.replace("_", " ") for f in FEATURES}
# features that are (partly) part of a type's tree definition -> associations are circular
DEFINITIONAL = {"PRO_DROP_SUBJECT": {"passive", "imperative"}, "CONJ_REDUCTION": {"coordination"},
                "NULL_OBJECT": {"ergative_clause"}, "IMPERATIVE_NULL_SUBJECT": {"imperative"},
                "SLUICING": {"wh_word"}, "COPULA_OMISSION": {"verbless", "copula_present"},
                "GAPPING_FORWARD": {"coordination"}, "GAPPING_BACKWARD": {"coordination"},
                "ANY_ELLIPSIS": set()}



# --------------------------------------------------------------------------- #
# Devanagari -> IAST (LaTeX accents), so Hindi words typeset with pdfLaTeX/T1
_V = {"अ": "a", "आ": r"\=a", "इ": "i", "ई": r"\={\i}", "उ": "u", "ऊ": r"\=u", "ऋ": r"\d{r}", "ए": "e",
      "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऍ": "e"}
_M = {"ा": r"\=a", "ि": "i", "ी": r"\={\i}", "ु": "u", "ू": r"\=u", "ृ": r"\d{r}", "े": "e", "ै": "ai",
      "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e"}
_C = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": r"\.n", "च": "c", "छ": "ch", "ज": "j", "झ": "jh",
      "ञ": r"\~n", "ट": r"\d{t}", "ठ": r"\d{t}h", "ड": r"\d{d}", "ढ": r"\d{d}h", "ण": r"\d{n}", "त": "t",
      "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y",
      "र": "r", "ल": "l", "व": "v", "श": r"\'s", "ष": r"\d{s}", "स": "s", "ह": "h"}
_NUK = {"क": "q", "ख": "kh", "ग": "g", "ज": "z", "ड": r"\d{r}", "ढ": r"\d{r}h", "फ": "f"}
_S = {"ं": r"\d{m}", "ँ": r"\d{m}", "ः": r"\d{h}", "।": ".", "॥": ".", "ऽ": "'"}
_DIG = str.maketrans("०१२३४५६७८९", "0123456789")


def translit(text):
    import unicodedata
    t = unicodedata.normalize("NFD", str(text)).translate(_DIG)
    out, i = [], 0
    while i < len(t):
        ch = t[i]
        if ch in _C:
            cons = _C[ch]
            j = i + 1
            if j < len(t) and t[j] == "़":
                cons = _NUK.get(ch, cons); j += 1
            out.append(cons)
            nxt = t[j] if j < len(t) else ""
            if nxt in _M:
                out.append(_M[nxt]); j += 1
            elif nxt == "्":
                j += 1
            else:
                word_end = not nxt or not ("ऀ" <= nxt <= "ॿ") or nxt in "।॥"
                if not word_end or len(out) == 1:
                    out.append("a")
            i = j
            continue
        if ch in _V:
            out.append(_V[ch])
        elif ch in _S:
            out.append(_S[ch])
        elif ch == "़" or ch == "्":
            pass
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def esc(s):
    s = str(s).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")
    return translit(s) if any("\u0900" <= c <= "\u097f" for c in s) else s


def num(x, d=0):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return TBD
    return f"{x:,.{d}f}".replace(",", "{,}")


class Out:
    def __init__(self, d):
        self.d = d
        os.makedirs(d, exist_ok=True)
        self.macros = {}

    def table(self, name, body):
        with open(os.path.join(self.d, name + ".tex"), "w", encoding="utf-8") as f:
            f.write(body)
        print("wrote", name)

    def macro(self, name, value):
        self.macros[name] = value

    def flush(self):
        with open(os.path.join(self.d, "numbers.tex"), "w", encoding="utf-8") as f:
            f.write("% generated by scripts/make_tables.py -- do not edit\n")
            for k, v in sorted(self.macros.items()):
                f.write(f"\\providecommand{{\\{k}}}{{{v}}}\n")
        print("wrote numbers")


def tree_sentence(r):
    toks = [Token(text=w["form"], lemma=w["lemma"], upos=w["upos"], feats=w["feats"], head=w["head"],
                  deprel=w["deprel"], is_punct=w["upos"] == "PUNCT") for w in r["tree"]]
    return Sentence(text=r["text"], tokens=toks)


# --------------------------------------------------------------------------- #
def hdtb(o, ud_dir, figdir):
    rows = list(TreebankTeacher(ud_dir))
    n = len(rows)
    ntok = sum(len(r["words"]) for r in rows)
    by_split = Counter(r["split"] for r in rows)
    o.macro("HDTBSents", num(n)); o.macro("HDTBTokens", num(ntok))
    for sp in ("train", "dev", "test"):
        o.macro(f"HDTB{sp.capitalize()}Sents", num(by_split[sp]))
    cnt = {sp: Counter() for sp in ("train", "dev", "test")}
    any_e = 0
    relpos = defaultdict(list)
    for r in rows:
        pos = [t for t in TREE_TYPES if r["votes"][t]]
        any_e += bool(pos)
        for t in pos:
            cnt[r["split"]][t] += 1
        for g, t in r["gaps"]:
            relpos[t].append(g / max(1, len(r["words"])))
    lo, hi = wilson_ci(any_e, n)
    o.macro("HDTBAnyN", num(any_e)); o.macro("HDTBAnyPct", num(100 * any_e / n, 2))
    o.macro("HDTBAnyCI", f"{100 * lo:.2f}--{100 * hi:.2f}")
    lines = []
    for t in TREE_TYPES:
        tot = sum(cnt[s][t] for s in cnt)
        lo, hi = wilson_ci(tot, n)
        lines.append(f"{SHORT[t]} & {cnt['train'][t]} & {cnt['dev'][t]} & {cnt['test'][t]} & {tot} & "
                     f"{1000 * tot / n:.2f} & [{1000 * lo:.2f}, {1000 * hi:.2f}] \\\\")
        o.macro("HDTBRate" + t.replace("_", "").title().replace(" ", ""), f"{1000 * tot / n:.2f}")
        o.macro("HDTBN" + t.replace("_", "").title(), str(tot))
    o.table("tab_hdtb_dist", "\n".join([
        r"\begin{tabular}{@{}lrrrrrr@{}}", r"\toprule",
        r"Type & train & dev & test & total & per 1k & 95\% CI \\", r"\midrule", *lines,
        r"\midrule", f"Any (sentences) & {sum(1 for r in rows if r['split']=='train' and any(r['votes'].values()))} & "
        f"{sum(1 for r in rows if r['split']=='dev' and any(r['votes'].values()))} & "
        f"{sum(1 for r in rows if r['split']=='test' and any(r['votes'].values()))} & {any_e} & "
        f"{1000 * any_e / n:.2f} & \\\\", r"\bottomrule", r"\end{tabular}"]))

    # mean relative gap position per type
    for t in ("PRO_DROP_SUBJECT", "CONJ_REDUCTION", "NP_ELLIPSIS"):
        if relpos[t]:
            o.macro("HDTBGapPos" + t.replace("_", "").title(), f"{np.median(relpos[t]):.2f}")

    # licensing features (gold morphosyntax)
    S = [tree_sentence(r) for r in rows]
    F = pd.DataFrame([sentence_features(s) for s in S], columns=FEATURES)
    Y = pd.DataFrame([{t: r["votes"][t] for t in TREE_TYPES} for r in rows])
    Y["ANY_ELLIPSIS"] = (Y.sum(1) > 0).astype(int)
    keep_types = [t for t in ["PRO_DROP_SUBJECT", "CONJ_REDUCTION", "NP_ELLIPSIS", "ANY_ELLIPSIS"] if Y[t].sum() >= 40]
    L = logistic_effects(F, Y[keep_types], min_pos=40, n_boot=1000, seed=1)
    A = association(F, Y[keep_types], min_pos=40)
    L.to_csv(os.path.join(o.d, "hdtb_logistic.csv"), index=False)
    A.to_csv(os.path.join(o.d, "hdtb_association.csv"), index=False)
    feats = [f for f in FEATURES if f in set(L["feature"])]
    robust_any = L[L["robust"]].groupby("feature").size()
    feats = [f for f in feats if f in robust_any.index]
    HEAD = {"PRO_DROP_SUBJECT": "Pro-drop", "CONJ_REDUCTION": "Conj.\\ red.", "NP_ELLIPSIS": "NP ell.",
            "ANY_ELLIPSIS": "Any"}
    hdr = " & ".join(HEAD.get(t, SHORT[t]) for t in keep_types)
    lines = []
    for f in feats:
        cells = []
        for t in keep_types:
            r = L[(L.type == t) & (L.feature == f)]
            if not len(r):
                cells.append("--"); continue
            r = r.iloc[0]
            c = f"{r['coef_log_odds']:+.2f}".replace("-", "$-$")
            if f in DEFINITIONAL.get(t, set()):
                c = f"({c})$^\\dagger$"
            elif r["robust"]:
                c = f"\\textbf{{{c}}}"
            cells.append(c)
        lines.append(f"{FEAT_TEX[f]} & " + " & ".join(cells) + r" \\")
    o.table("tab_hdtb_features", "\n".join([
        r"\begin{tabular}{@{}l" + "r" * len(keep_types) + r"@{}}", r"\toprule",
        "Feature & " + hdr + r" \\", r"\midrule", *lines, r"\bottomrule", r"\end{tabular}"]))
    # a few numbers for the text
    def coef(t, f):
        r = L[(L.type == t) & (L.feature == f)]
        return f"{r.iloc[0]['coef_log_odds']:+.2f}".replace("-", "$-$") if len(r) else TBD
    def orr(t, f):
        r = A[(A.type == t) & (A.feature == f)]
        return (f"{r.iloc[0]['odds_ratio']:.2f}", r.iloc[0]["OR_CI95"].replace("[", "").replace("]", "").replace(", ", "--")) \
            if len(r) else (TBD, TBD)
    for t in keep_types:
        for f in FEATURES:
            key = (t + "_" + f).replace("_", "")
            o.macro("Coef" + key.title().replace(" ", ""), coef(t, f))
            v, ci = orr(t, f)
            o.macro("OR" + key.title(), v); o.macro("ORCI" + key.title(), ci)

    # figures
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "font.family": "serif"})
    tot = {t: sum(cnt[s][t] for s in cnt) for t in TREE_TYPES}
    order = sorted([t for t in TREE_TYPES if tot[t] > 0], key=lambda t: tot[t])
    fig, ax = plt.subplots(figsize=(4.6, 2.1))
    vals = [1000 * tot[t] / n for t in order]
    ci = [wilson_ci(tot[t], n) for t in order]
    err = np.array([[v - 1000 * c[0] for v, c in zip(vals, ci)], [1000 * c[1] - v for v, c in zip(vals, ci)]])
    ax.barh([SHORT[t] for t in order], vals, xerr=err, color="#4C72B0", capsize=2, height=0.6)
    ax.set_xlabel("sentences per 1,000 (95% Wilson CI)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "hdtb_rates.pdf")); plt.close(fig)

    fig, ax = plt.subplots(figsize=(4.6, 1.9))
    for t, c in (("PRO_DROP_SUBJECT", "#4C72B0"), ("CONJ_REDUCTION", "#DD8452"), ("NP_ELLIPSIS", "#55A868")):
        if relpos[t]:
            ax.hist(relpos[t], bins=10, range=(0, 1), histtype="step", lw=1.4, color=c, density=True, label=SHORT[t])
    ax.set_xlabel("relative position of the gap in the sentence"); ax.set_ylabel("density")
    ax.legend(frameon=False, fontsize=7); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "hdtb_gappos.pdf")); plt.close(fig)
    return rows


# --------------------------------------------------------------------------- #
def annotator(o, d):
    m = None
    p = os.path.join(d, "test_metrics.json") if d else None
    if p and os.path.exists(p):
        m = json.load(open(p))
    cells = [num(m[k], 2) if m else TBD for k in ("UPOS", "UFeats", "Lemma", "UAS", "LAS")]
    enc = TBD
    if d and os.path.exists(os.path.join(d, "annotator_meta.json")):
        enc = esc(json.load(open(os.path.join(d, "annotator_meta.json"))).get("encoder", "?"))
    for k, c in zip(("UPOS", "UFeats", "Lemma", "UAS", "LAS"), cells):
        o.macro("Ann" + k, c)
    o.table("tab_annotator", "\n".join([
        r"\begin{tabular}{@{}lrrrrr@{}}", r"\toprule", r"Encoder & UPOS & UFeats & Lemma & UAS & LAS \\", r"\midrule",
        f"{enc} & " + " & ".join(cells) + r" \\", r"\bottomrule", r"\end{tabular}"]))


def teachers(o, d):
    p = os.path.join(d, "teacher_reliability.json") if d else None
    R = json.load(open(p)) if p and os.path.exists(p) else None
    tch = ["treebank", "parser", "mlm", "llm"]
    lines = []
    for t in ["PRO_DROP_SUBJECT", "CONJ_REDUCTION", "NULL_OBJECT", "NP_ELLIPSIS", "GAPPING_FORWARD", "COPULA_OMISSION"]:
        cells = []
        for te in tch:
            if R and t in R and te in R[t]:
                x = R[t][te]
                cells.append(f"{x['sensitivity']:.2f}/{x['specificity']:.3f}")
            else:
                cells.append(TBD if R is None else "--")
        lines.append(f"{SHORT[t]} & " + " & ".join(cells) + r" \\")
    o.table("tab_teachers", "\n".join([
        r"\begin{tabular}{@{}lcccc@{}}", r"\toprule", r"Type & treebank & parser & MLM probe & LLM \\", r"\midrule",
        *lines, r"\bottomrule", r"\end{tabular}"]))


def detector_eval(o, det_dir, ud_dir, hdtb_rows):
    """Detector vs. tree-derived labels on the HDTB test split + predicted rates on all of HDTB."""
    res, rates = None, {}
    if det_dir and os.path.exists(os.path.join(det_dir, "model.pt")):
        from hindi_ellipsis.detector import EllipsisDetector
        from hindi_ellipsis.evaluation import evaluate_treebank
        det = EllipsisDetector.from_pretrained(det_dir)
        res = evaluate_treebank(det, ud_dir, "test")
        preds = det.detect_batch([" ".join(r["words"]) for r in hdtb_rows])
        n = len(hdtb_rows)
        for t in TYPES:
            rates[t] = 1000 * sum(any(d.type == t for d in p) for p in preds) / n
        rates["ANY"] = 1000 * sum(bool(p) for p in preds) / n
    lines = []
    for t in ["PRO_DROP_SUBJECT", "CONJ_REDUCTION", "NP_ELLIPSIS", "NULL_OBJECT"]:
        if res is not None and len(res) and t in set(res["type"]):
            r = res[res.type == t].iloc[0]
            lines.append(f"{SHORT[t]} & {int(r['support'])} & {r['precision']:.2f} & {r['recall']:.2f} & {r['f1']:.2f} & "
                         f"{r['gap_exact']:.2f} & {r['gap_within_1']:.2f} \\\\")
        else:
            lines.append(f"{SHORT[t]} & " + " & ".join([TBD] * 6) + r" \\")
    o.table("tab_det_hdtb", "\n".join([
        r"\begin{tabular}{@{}lrrrrrr@{}}", r"\toprule",
        r"Type & support & P & R & F1 & gap exact & gap $\pm1$ \\", r"\midrule", *lines, r"\bottomrule", r"\end{tabular}"]))
    return rates


def gold_eval(o, p):
    df = pd.read_csv(p) if p and os.path.exists(p) else None
    lines = []
    if df is not None and len(df):
        for _, r in df.iterrows():
            lines.append(f"{SHORT.get(r['type'], esc(r['type']))} & {int(r['support'])} & {r['precision']:.2f} & "
                         f"{r['recall']:.2f} & {r['f1']:.2f} & {esc(r['f1_CI95'])} \\\\")
        o.macro("GoldMacroF", f"{df['f1'].mean():.2f}")
    else:
        lines.append(r"\multicolumn{6}{c}{\tbd{} \emph{(run hindi-ellipsis evaluate on the annotated sample)}} \\")
        o.macro("GoldMacroF", TBD)
    o.table("tab_det_gold", "\n".join([
        r"\begin{tabular}{@{}lrrrrr@{}}", r"\toprule", r"Type & support & P & R & F1 & F1 95\% CI \\", r"\midrule",
        *lines, r"\bottomrule", r"\end{tabular}"]))


def indic(o, d, hdtb_rates):
    S = None
    if d and os.path.exists(os.path.join(d, "summary.json")):
        S = json.load(open(os.path.join(d, "summary.json")))
    o.macro("IndicSents", num(S["n_sentences"]) if S else TBD)
    o.macro("IndicTokens", num(S["n_tokens"]) if S else TBD)
    o.macro("IndicAnyPct", num(100 * S["ellipsis_rate"], 2) if S else TBD)
    o.macro("IndicAnyCI", f"{100 * S['ellipsis_rate_CI95'][0]:.2f}--{100 * S['ellipsis_rate_CI95'][1]:.2f}" if S else TBD)
    o.macro("IndicDup", num(S["preprocessing"].get("dropped_as_duplicates", 0)) if S else TBD)
    o.macro("IndicRejected", num(sum(S["preprocessing"].get("rejected_by_quality_filter", {}).values())) if S else TBD)
    o.macro("IndicLenEll", num(S["mean_len_ellipsis"], 1) if S else TBD)
    o.macro("IndicLenNo", num(S["mean_len_no_ellipsis"], 1) if S else TBD)
    T = pd.read_csv(os.path.join(d, "type_counts.csv")) if d and os.path.exists(os.path.join(d, "type_counts.csv")) else None
    lines = []
    for t in TYPES:
        hr = num(hdtb_rates.get(t), 2) if hdtb_rates else TBD
        if T is not None and t in set(T["type"]):
            r = T[T.type == t].iloc[0]
            lo_, hi_ = [float(x) for x in str(r['per_1000_CI95']).strip("[]").split(",")]
            lines.append(f"{SHORT[t]} & {FAMILY[t][0]} & {hr} & {r['per_1000']:.2f} & [{lo_:.2f}, {hi_:.2f}] & "
                         f"{r['mean_confidence']:.2f} \\\\")
        else:
            lines.append(f"{SHORT[t]} & {FAMILY[t][0]} & {hr} & {TBD} & {TBD} & {TBD} \\\\")
    o.table("tab_indic_dist", "\n".join([
        r"\begin{tabular}{@{}llrrcr@{}}", r"\toprule",
        r"Type & Fam. & HDTB & IndicCorp & 95\% CI & conf. \\", r"\midrule", *lines,
        r"\bottomrule", r"\end{tabular}"]))
    # logistic effects on IndicCorp
    p = os.path.join(d, "feature_effects_logistic.csv") if d else None
    L = pd.read_csv(p) if p and os.path.exists(p) else None
    lines = []
    if L is not None and len(L):
        R = L[L["robust"]].copy()
        R["abs"] = R["coef_log_odds"].abs()
        for t, g in R.sort_values("abs", ascending=False).groupby("type", sort=False):
            if t == "ANY_ELLIPSIS":
                continue
            top = ", ".join(f"{FEAT_TEX[f]} ({c:+.1f})".replace("-", "$-$") for f, c in zip(g["feature"][:3], g["coef_log_odds"][:3]))
            lines.append(f"{SHORT.get(t, esc(t))} & {top} \\\\")
    if not lines:
        lines = [r"\multicolumn{2}{c}{\tbd{} \emph{(feature\_effects\_logistic.csv from hindi-ellipsis analyze)}} \\"]
    o.table("tab_indic_features", "\n".join([
        r"\begin{tabular}{@{}p{2.6cm}p{8.6cm}@{}}", r"\toprule", r"Type & Strongest robust effects (log-odds) \\", r"\midrule",
        *lines[:9], r"\bottomrule", r"\end{tabular}"]))
    # topics
    p = os.path.join(d, "topics.csv") if d else None
    TP = pd.read_csv(p) if p and os.path.exists(p) else None
    lines = []
    if TP is not None and len(TP):
        TPs = TP.sort_values("ellipsis_rate", ascending=False)
        for _, r in pd.concat([TPs.head(3), TPs.tail(2)]).iterrows():
            lines.append(f"T{int(r['topic'])} & {int(r['size'])} & {100 * r['ellipsis_rate']:.1f} & "
                         f"\\emph{{{esc(' '.join(str(r['top_terms']).split()[:5]))}}} \\\\")
    if not lines:
        lines = [r"\multicolumn{4}{c}{\tbd{} \emph{(topics.csv from hindi-ellipsis analyze)}} \\"]
    o.table("tab_indic_topics", "\n".join([
        r"\begin{tabular}{@{}lrrl@{}}", r"\toprule", r"Topic & size & ellipsis \% & top lemmas \\", r"\midrule",
        *lines, r"\bottomrule", r"\end{tabular}"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ud_dir", required=True)
    ap.add_argument("--annotator"); ap.add_argument("--silver"); ap.add_argument("--detector")
    ap.add_argument("--indic_results"); ap.add_argument("--gold_eval")
    ap.add_argument("--out", default="tables"); ap.add_argument("--figdir", default="figures")
    a = ap.parse_args()
    os.makedirs(a.figdir, exist_ok=True)
    o = Out(a.out)
    rows = hdtb(o, a.ud_dir, a.figdir)
    annotator(o, a.annotator)
    teachers(o, a.silver)
    rates = detector_eval(o, a.detector, a.ud_dir, rows)
    gold_eval(o, a.gold_eval)
    indic(o, a.indic_results, rates)
    o.flush()


if __name__ == "__main__":
    main()
