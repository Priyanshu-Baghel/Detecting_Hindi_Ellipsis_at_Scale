#!/usr/bin/env python
"""
Dependency-graph figures (tikz-dependency) for Hindi ellipsis.
Gold examples come straight from UD_Hindi-HDTB (human annotation); illustrative ones are hand-built.
The elided element is inserted as a node \\gapnode with dashed arcs.  Output: figures/dep_*.tex
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from make_tables import translit  # Devanagari -> IAST (LaTeX accents)
from hindi_ellipsis.teachers.tree import TreebankTeacher


def tikz(tokens, arcs, root, dashed=(), gap_label=None, gloss=None, colsep="0.55em"):
    """tokens: list of Devanagari words (use '∅' for the gap); arcs: (head_idx, dep_idx, label), 1-based."""
    dev = " \\& ".join("\\gapnode" if t == "∅" else f"\\hi{{{t}}}" for t in tokens)
    lat = " \\& ".join("{" + (gap_label or "[\\,]") + "}" if t == "∅" else f"{{\\textit{{{translit(t)}}}}}" for t in tokens)
    rows = [dev + " \\\\", lat + " \\\\"]
    if gloss:
        rows.append(" \\& ".join(f"{{\\tiny {g}}}" for g in gloss) + " \\\\")
    out = ["\\begin{dependency}[theme=simple, label style={font=\\tiny, fill=white, inner sep=1pt}, "
           "edge vertical padding=0.5ex, arc edge, arc angle=55]",
           f"\\begin{{deptext}}[column sep={colsep}, row sep=0.1ex]", *rows, "\\end{deptext}",
           f"\\deproot[edge height=2.6ex]{{{root}}}{{root}}"]
    for h, d, l in arcs:
        style = "[edge style={densely dashed, red!70!black}, label style={text=red!70!black}]" if (h, d) in dashed else ""
        out.append(f"\\depedge{style}{{{h}}}{{{d}}}{{{l}}}")
    out.append("\\end{dependency}")
    return "\n".join(out)


def from_gold(r, gap_type, gov_rel="nsubj", reattach=None):
    tree = [w for w in r["tree"] if w["upos"] != "PUNCT"]
    keep = {w["id"]: i + 1 for i, w in enumerate(tree)}
    gap = next(g for g, t in r["gaps"] if t == gap_type)
    gap = sum(1 for w in r["tree"][:gap] if w["upos"] != "PUNCT")   # index among non-punct words
    toks = [w["form"] for w in tree]
    toks.insert(gap, "∅")
    shift = lambda i: i + 1 if i > gap else i            # 1-based positions after inserting ∅
    pos = {wid: shift(i) for wid, i in keep.items()}
    gpos = gap + 1
    arcs, root = [], None
    for w in tree:
        if w["head"] == 0:
            root = pos[w["id"]]
        elif w["head"] in pos and not (reattach and w["id"] == reattach[0]):
            arcs.append((pos[w["head"]], pos[w["id"]], w["deprel"]))
    return toks, arcs, root, gpos, pos


def main(ud_dir, out="figures"):
    os.makedirs(out, exist_ok=True)
    rows = {r["text"]: r for r in TreebankTeacher(ud_dir)}
    find = lambda s: next(r for t, r in rows.items() if t.startswith(s))
    figs = {}

    # (a) gold: pro-drop, 3rd person  "∅ फिर पत्रकारिता शुरू कर दी ।"
    r = find("फिर पत्रकारिता शुरू कर दी")
    toks, arcs, root, g, pos = from_gold(r, "PRO_DROP_SUBJECT")
    arcs.append((root, g, "nsubj"))
    figs["dep_prodrop"] = tikz(toks, arcs, root, dashed={(root, g)}, gap_label="[\\textit{vah}]")

    # (b) gold: conjunction reduction "पुलिस ने आंसू गैस छोड़ी और ∅ फायरिंग की ।"
    r = find("पुलिस ने आंसू गैस छोड़ी और फायरिंग की")
    toks, arcs, root, g, pos = from_gold(r, "CONJ_REDUCTION")
    conj_verb = pos[8]
    arcs.append((conj_verb, g, "nsubj"))
    figs["dep_conjred"] = tikz(toks, arcs, root, dashed={(conj_verb, g)}, gap_label="[\\textit{pulis=ne}]")

    # (c) gold: NP ellipsis "इनमें से अधिकतर ∅ बेलदार हैं ।"  (reconstructed: अधिकतर modifies an elided noun)
    r = find("इनमें से अधिकतर बेलदार हैं")
    toks, arcs, root, g, pos = from_gold(r, "NP_ELLIPSIS", reattach=(3,))
    adhik = pos[3]
    arcs = [a for a in arcs if a[1] != adhik]
    arcs += [(root, g, "nsubj"), (g, adhik, "det")]
    figs["dep_npell"] = tikz(toks, arcs, root, dashed={(root, g), (g, adhik)}, gap_label="[\\textit{log}]")

    # (d) illustrative: forward gapping  राम ने चाय पी और सीता ने कॉफ़ी ∅
    toks = ["राम", "ने", "चाय", "पी", "और", "सीता", "ने", "कॉफ़ी", "∅"]
    arcs = [(4, 1, "nsubj"), (1, 2, "case"), (4, 3, "obj"), (4, 9, "conj"), (9, 5, "cc"), (9, 6, "nsubj"),
            (6, 7, "case"), (9, 8, "obj")]
    figs["dep_gapping"] = tikz(toks, arcs, 4, dashed={(4, 9), (9, 5), (9, 6), (9, 8)}, gap_label="[\\textit{p\\={\\i}}]",
                               gloss=["Ram", "ERG", "tea", "drank.F", "and", "Sita", "ERG", "coffee", ""])

    # (e) illustrative: null object with agreement  उसने ∅ खा ली
    toks = ["उसने", "∅", "खा", "ली"]
    arcs = [(3, 1, "nsubj"), (3, 2, "obj"), (3, 4, "compound")]
    figs["dep_nullobj"] = tikz(toks, arcs, 3, dashed={(3, 2)}, gap_label="[\\textit{ro\\d{t}\\={\\i}}.F]",
                               gloss=["3SG.ERG", "", "eat", "take.PFV.F"])

    # (f) gold: comparative  "यानी जो संस्थान जितना ∅ बचाएगा उतना रिवार्ड पाएगा ।"
    r = find("यानी जो संस्थान जितना बचाएगा")
    toks, arcs, root, g, pos = from_gold(r, "NP_ELLIPSIS")
    figs["dep_jitna"] = tikz(toks, arcs, root, colsep="0.4em")

    for k, v in figs.items():
        open(os.path.join(out, k + ".tex"), "w", encoding="utf-8").write(v + "\n")
        print("wrote", k)


if __name__ == "__main__":
    main(sys.argv[1])
