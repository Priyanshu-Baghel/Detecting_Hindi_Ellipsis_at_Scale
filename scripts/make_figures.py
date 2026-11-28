#!/usr/bin/env python
"""All data figures for the paper (vector PDF). Inputs: data/ (parsed IndicCorp report) and tables/ (HDTB results)."""
import json
import os

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

plt.rcParams.update({"font.size": 7.5, "font.family": "serif", "axes.titlesize": 8, "axes.labelsize": 7.5,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "pdf.fonttype": 42})
D, T, F = "data", "tables", "figures"
os.makedirs(F, exist_ok=True)
SHORT = {"PRO_DROP_SUBJECT": "Pro-drop subject", "IMPERATIVE_NULL_SUBJECT": "Imperative null subj.",
         "NULL_OBJECT": "Null object", "CONJ_REDUCTION": "Conj. reduction", "GAPPING_FORWARD": "Gapping (fwd)",
         "GAPPING_BACKWARD": "Gapping (bwd)", "STRIPPING": "Stripping", "VERB_STRANDING": "Verb stranding",
         "SLUICING": "Sluicing", "COMPARATIVE_ELLIPSIS": "Comparative", "NP_ELLIPSIS": "NP ellipsis",
         "COPULA_OMISSION": "Copula omission", "FRAGMENT_ANSWER": "Fragment answer", "ANY_ELLIPSIS": "Any ellipsis"}
FAMCOL = {"ARGUMENT": "#4C72B0", "CLAUSAL": "#DD8452", "NOMINAL": "#55A868", "DISCOURSE": "#8172B3"}
CUE = {"has_coordination": "coordination", "long_sentence_gt20": "long (>20 tok.)", "has_ergative_ne": "ergative ne",
       "has_vala": "vālā", "is_verbless": "verbless", "has_imperative_form": "imperative form",
       "has_negation": "negation", "has_1sg_agreement": "1sg agreement", "has_wh": "wh-word",
       "is_question": "question", "has_overt_pronoun_subj": "overt pron. subj.", "has_indefinite": "indefinite",
       "has_focus_particle": "focus particle"}
# cues that are (part of) the detection rule of the type -> association is definitional
DEF = {"GAPPING_BACKWARD": {"has_coordination"}, "GAPPING_FORWARD": {"has_coordination"},
       "VERB_STRANDING": {"has_coordination"}, "CONJ_REDUCTION": {"has_coordination"},
       "STRIPPING": {"has_coordination", "has_negation", "is_question"}, "COPULA_OMISSION": {"is_verbless", "has_negation"},
       "PRO_DROP_SUBJECT": {"has_1sg_agreement"}, "NP_ELLIPSIS": {"has_vala"},
       "IMPERATIVE_NULL_SUBJECT": {"has_imperative_form"}, "NULL_OBJECT": {"has_ergative_ne"},
       "SLUICING": {"has_wh", "is_question", "has_indefinite", "has_negation"},
       "FRAGMENT_ANSWER": {"is_verbless", "has_negation"}, "COMPARATIVE_ELLIPSIS": set()}


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(F, name))
    plt.close(fig)
    print("wrote", name)


types = pd.read_csv(os.path.join(D, "indic_types.csv"))
for c in ("sentences", "instances", "per_1000_sentences", "mean_confidence", "share_of_ellipsis_sentences"):
    types[c] = types[c].astype(float)
hdtb_h = pd.read_csv(os.path.join(T, "exp2b_hdtb_heuristic_rates.csv")).set_index("type")
val = pd.read_csv(os.path.join(T, "exp2b_subtype_precision.csv"))

# ---------------- Fig: IndicCorp candidate rates (+ mean confidence) ----------------
t = types.sort_values("per_1000_sentences")
fig, ax = plt.subplots(figsize=(4.7, 2.7))
ax.barh([SHORT[x] for x in t["type"]], t["per_1000_sentences"], color=[FAMCOL[f] for f in t["family"]], height=0.65)
for y, (v, c) in enumerate(zip(t["per_1000_sentences"], t["mean_confidence"])):
    ax.text(v + 0.3, y, f"{v:.2f}  (conf. {c:.2f})", va="center", fontsize=6)
ax.set_xlabel("candidate sentences per 1,000 (IndicCorp v2 Hindi, n = 293.6M)")
ax.set_xlim(0, 40)
for f, c in FAMCOL.items():
    ax.bar(0, 0, color=c, label=f.title())
ax.legend(frameon=False, fontsize=6, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "indic_rates.pdf")

# ---------------- Fig: cue heatmap (log10 OR), definitional cues hatched ----------------
cues = pd.read_csv(os.path.join(D, "indic_cues.csv"))
cues["odds_ratio"] = cues["odds_ratio"].astype(float)
order_t = list(types.sort_values("per_1000_sentences", ascending=False)["type"])
order_c = [c for c in CUE if c in set(cues["cue"])]
M = np.full((len(order_t), len(order_c)), np.nan)
for _, r in cues.iterrows():
    M[order_t.index(r["type"]), order_c.index(r["cue"])] = np.log10(r["odds_ratio"])
fig, ax = plt.subplots(figsize=(5.2, 3.2))
Mc = np.clip(M, -1, 2.5)
im = ax.imshow(Mc, cmap="RdBu_r", norm=TwoSlopeNorm(vcenter=0, vmin=-1, vmax=2.5), aspect="auto")
for i, ty in enumerate(order_t):
    for j, cu in enumerate(order_c):
        if np.isnan(M[i, j]):
            continue
        orv = 10 ** M[i, j]
        txt = f"{orv:.1f}" if orv < 100 else (f"{orv:.0f}" if orv < 1e4 else ">10⁴")
        dfn = cu in DEF.get(ty, set())
        ax.text(j, i, ("†" if dfn else "") + txt, ha="center", va="center", fontsize=5,
                color="white" if abs(Mc[i, j]) > 1.4 else "black", style="italic" if dfn else "normal")
ax.set_xticks(range(len(order_c))); ax.set_xticklabels([CUE[c] for c in order_c], rotation=50, ha="right")
ax.set_yticks(range(len(order_t))); ax.set_yticklabels([SHORT[x] for x in order_t])
cb = fig.colorbar(im, ax=ax, shrink=0.8); cb.set_label("log$_{10}$ odds ratio")
save(fig, "indic_cue_heatmap.pdf")

# ---------------- Fig: validation precision by subtype ----------------
v = val[val["checked"] > 0].copy()
v["label"] = [f"{SHORT[a]}: {b.replace('वाला', 'vālā').replace('_', ' ').replace('तुम', 'tum').replace('आप', 'āp')}"
              for a, b in zip(v["type"], v["subtype"])]
v = v.sort_values("precision")
fig, ax = plt.subplots(figsize=(4.7, 2.9))
y = np.arange(len(v))
err = np.array([v["precision"] - v["ci_lo"], v["ci_hi"] - v["precision"]])
cols = ["#C44E52" if p < 0.2 else "#DD8452" if p < 0.6 else "#55A868" for p in v["precision"]]
ax.barh(y, v["precision"], xerr=err, color=cols, height=0.65, capsize=1.5, error_kw={"lw": 0.7})
for yi, (p, n) in enumerate(zip(v["precision"], v["checked"])):
    ax.text(1.04, yi, f"{p:.2f} (n={n})", va="center", fontsize=5.5)
ax.set_yticks(y); ax.set_yticklabels(v["label"], fontsize=6)
ax.set_xlim(0, 1.25); ax.set_xticks([0, .2, .4, .6, .8, 1])
ax.set_xlabel("precision vs. treebank-feature checks (95% Wilson CI)")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "validation_precision.pdf")

# ---------------- Fig: raw vs validation-adjusted IndicCorp instances ----------------
adj = val.dropna(subset=["indic_adjusted"]).groupby("type")[["indic_instances", "indic_adjusted", "indic_adj_lo", "indic_adj_hi"]].sum()
raw_tot = types.set_index("type")["instances"]
cov = val.dropna(subset=["indic_adjusted"]).groupby("type")["indic_instances"].sum()
rows = []
for ty in adj.index:
    if ty == "COPULA_OMISSION":       # HDTB has no headlines: precision not transferable (discussed in text)
        continue
    unval = raw_tot[ty] - cov[ty]         # instances in subtypes without a usable gold check
    rows.append((ty, raw_tot[ty], adj.loc[ty, "indic_adjusted"], adj.loc[ty, "indic_adj_lo"], adj.loc[ty, "indic_adj_hi"], unval))
R = pd.DataFrame(rows, columns=["type", "raw", "adj", "lo", "hi", "unvalidated"]).sort_values("raw")
fig, ax = plt.subplots(figsize=(4.7, 1.9))
yy = np.arange(len(R))
ax.barh(yy + 0.18, R["raw"] / 1e6, height=0.35, color="#BBBBBB", label="candidate instances (detector output)")
ax.barh(yy - 0.18, R["adj"] / 1e6, height=0.35, color="#4C72B0",
        xerr=[(R["adj"] - R["lo"]) / 1e6, (R["hi"] - R["adj"]) / 1e6], capsize=1.5, error_kw={"lw": 0.7},
        label="precision-adjusted candidates (true detections)")
ax.set_yticks(yy); ax.set_yticklabels([SHORT[x] for x in R["type"]])
ax.set_xlabel("instances in IndicCorp (millions)")
ax.legend(frameon=False, fontsize=6, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "raw_vs_adjusted.pdf")
R.to_csv(os.path.join(T, "raw_vs_adjusted.csv"), index=False)

# ---------------- Fig: same instrument, two corpora ----------------
cmp_ = types.set_index("type")[["per_1000_sentences"]].join(hdtb_h[["hdtb_heur_per1000", "ci_lo", "ci_hi"]])
cmp_ = cmp_.sort_values("per_1000_sentences")
fig, ax = plt.subplots(figsize=(4.7, 2.5))
yy = np.arange(len(cmp_))
ax.scatter(cmp_["per_1000_sentences"], yy, marker="o", color="#DD8452", label="IndicCorp v2 (web + news)", zorder=3, s=14)
h = cmp_["hdtb_heur_per1000"].replace(0, np.nan)
ax.errorbar(h, yy, xerr=[h - cmp_["ci_lo"].where(cmp_["ci_lo"] > 0, h * 0.999), cmp_["ci_hi"] - h],
            fmt="s", color="#4C72B0", ms=3, lw=0.7, capsize=1.5, label="UD_Hindi-HDTB (edited news)", zorder=2)
for yi in yy:
    ax.plot([cmp_["per_1000_sentences"].iloc[yi], h.iloc[yi]], [yi, yi], color="#999999", lw=0.5, zorder=1)
ax.set_xscale("log"); ax.set_xlim(0.03, 80)
ax.set_yticks(yy); ax.set_yticklabels([SHORT[x] for x in cmp_.index])
ax.set_xlabel("heuristic candidates per 1,000 sentences (log scale)")
ax.legend(frameon=False, fontsize=6, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "cross_corpus.pdf")

# ---------------- Fig: topic x type heatmap ----------------
tp = pd.read_csv(os.path.join(D, "indic_topics.csv"))
rc = [c for c in tp.columns if c.startswith("rate_")]
tp = tp.sort_values("ellipsis_rate", ascending=False)
M = tp[rc].astype(float).values * 1000
fig, axs = plt.subplots(1, 2, figsize=(4.9, 2.4), gridspec_kw={"width_ratios": [1, 6]})
axs[0].imshow(tp[["ellipsis_rate"]].astype(float).values * 100, cmap="Greens", aspect="auto")
for i, v_ in enumerate(tp["ellipsis_rate"].astype(float)):
    axs[0].text(0, i, f"{100 * v_:.1f}", ha="center", va="center", fontsize=6)
axs[0].set_xticks([0]); axs[0].set_xticklabels(["any (%)"], rotation=50, ha="right")
axs[0].set_yticks(range(len(tp))); axs[0].set_yticklabels([f"T{t} (n={s})" for t, s in zip(tp["topic"], tp["size"])])
im = axs[1].imshow(M, cmap="viridis", aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        axs[1].text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=5.5, color="white" if M[i, j] < M.max() * 0.6 else "black")
axs[1].set_xticks(range(len(rc))); axs[1].set_xticklabels([SHORT[c[5:]] for c in rc], rotation=50, ha="right")
axs[1].set_yticks([])
cb = fig.colorbar(im, ax=axs[1], shrink=0.85); cb.set_label("per 1,000 sentences")
save(fig, "topic_heatmap.pdf")

# ---------------- Fig: HDTB logistic coefficient heatmap (all features) ----------------
L = pd.read_csv(os.path.join(T, "hdtb_logistic.csv"))
piv = L.pivot_table(index="feature", columns="type", values="coef_log_odds")
rob = L.pivot_table(index="feature", columns="type", values="robust", aggfunc="first")
cols = [c for c in ["PRO_DROP_SUBJECT", "CONJ_REDUCTION", "NP_ELLIPSIS", "ANY_ELLIPSIS"] if c in piv.columns]
feats = [f for f in piv.index if rob.loc[f, cols].astype(bool).any()]
P = piv.loc[feats, cols]
fig, ax = plt.subplots(figsize=(3.6, 3.2))
lim = 4
im = ax.imshow(np.clip(P.values, -lim, lim), cmap="RdBu_r", vmin=-lim, vmax=lim, aspect="auto")
DEFH = {"PRO_DROP_SUBJECT": {"passive", "imperative"}, "CONJ_REDUCTION": {"coordination"}}
for i, f in enumerate(feats):
    for j, c in enumerate(cols):
        val_ = P.values[i, j]
        star = "*" if bool(rob.loc[f, c]) else ""
        dg = "†" if f in DEFH.get(c, set()) else ""
        ax.text(j, i, f"{dg}{val_:+.1f}{star}", ha="center", va="center", fontsize=5.5,
                color="white" if abs(val_) > 2.5 else "black")
ax.set_xticks(range(len(cols))); ax.set_xticklabels([SHORT[c] for c in cols], rotation=30, ha="right")
ax.set_yticks(range(len(feats))); ax.set_yticklabels([f.replace("_", " ") for f in feats])
cb = fig.colorbar(im, ax=ax, shrink=0.8); cb.set_label("log-odds (L2 logistic regression)")
save(fig, "hdtb_logit_heatmap.pdf")

# ---------------- Appendix: subtype composition ----------------
sub = pd.read_csv(os.path.join(D, "indic_subtypes.csv"))
sub["instances"] = sub["instances"].astype(int)
fig, ax = plt.subplots(figsize=(4.9, 2.8))
tt = list(types.sort_values("instances")["type"])
left = np.zeros(len(tt))
cmap = plt.get_cmap("tab20")
k = 0
for ty_i, ty in enumerate(tt):
    s = sub[sub.type == ty].sort_values("instances", ascending=False)
    lft = 0
    for _, r in s.iterrows():
        w = r["instances"] / 1e6
        ax.barh(ty_i, w, left=lft, color=cmap(k % 20), height=0.7, edgecolor="white", lw=0.3)
        if w > 0.6:
            name = r["subtype"].replace("वाला", "vālā").replace("तुम", "tum").replace("आप", "āp").replace("_", " ")
            name = name.replace("जितना", "jitnā").replace("उतना", "utnā").replace("नहीं", "nahī̃").replace("भी", "bhī")
            ax.text(lft + w / 2, ty_i, name[:22], ha="center", va="center", fontsize=4.6, color="white")
        lft += w
        k += 1
ax.set_yticks(range(len(tt))); ax.set_yticklabels([SHORT[x] for x in tt])
ax.set_xlabel("candidate instances (millions), split by subtype")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "subtype_composition.pdf")

# ---------------- Appendix: silhouette vs k ----------------
summ = json.load(open(os.path.join(D, "indic_summary.json")))
sil = {int(k): v for k, v in summ["silhouette"].items()}
fig, ax = plt.subplots(figsize=(3.0, 1.6))
ax.plot(list(sil), list(sil.values()), marker="o", ms=3, color="#4C72B0")
ax.axvline(13, color="#C44E52", ls="--", lw=0.8)
ax.text(13.1, min(sil.values()), "13 = number of\ndetected types", fontsize=5.5, color="#C44E52", va="bottom")
ax.set_xlabel("k (k-means)"); ax.set_ylabel("silhouette")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "silhouette.pdf")
