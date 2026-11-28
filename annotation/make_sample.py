#!/usr/bin/env python
"""
Build a stratified, blinded sample for MANUAL Hindi ellipsis annotation (reviewer Experiment A).

Strata (UD_Hindi-HDTB, edited news):
  * detector-positive sentences for each detector type (up to --per_stratum each)
  * treebank-reference-positive sentences for each tree-derived type (up to --per_stratum each)
  * sentences that are negative for both (--negatives), so that recall / false negatives can be estimated
Optionally (--indiccorp FILE ...) a random sample of IndicCorp web/news lines is added with the same
fields, so detector precision can be compared across sources (reviewer Experiment C).

Outputs
  sample_key.csv          item_id, source, stratum, detector types/subtypes, treebank-derived types (KEEP HIDDEN)
  annotator_A.csv / annotator_B.csv   item_id, sentence + empty annotation columns (blind, shuffled)
"""
import argparse, csv, random
from collections import defaultdict
from hindi_ellipsis.teachers.tree import TreebankTeacher, TREE_TYPES
from hindi_ellipsis.legacy.rules import detect_all

COLS = ["has_ellipsis (yes/no/unsure)", "types (semicolon-separated, see guidelines)", "omitted material (reconstruct)",
        "recovered from (agreement/parallel clause/discourse/situation)", "confidence (1-3)", "notes"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ud_dir", required=True)
    ap.add_argument("--per_stratum", type=int, default=40)
    ap.add_argument("--negatives", type=int, default=150)
    ap.add_argument("--indiccorp", nargs="*", default=[])
    ap.add_argument("--indiccorp_n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=13)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    strata = defaultdict(list)
    for i, r in enumerate(TreebankTeacher(a.ud_dir)):
        sent = " ".join(r["words"])
        dets = detect_all(sent)
        dtypes = sorted({d.type for d in dets})
        ttypes = sorted(t for t in TREE_TYPES if r["votes"][t])
        item = {"source": "HDTB-" + r["split"], "sentence": sent,
                "detector_types": ";".join(dtypes), "detector_subtypes": ";".join(sorted({f"{d.type}/{d.subtype}" for d in dets})),
                "treebank_types": ";".join(ttypes)}
        for t in dtypes:
            strata["det:" + t].append(item)
        for t in ttypes:
            strata["tree:" + t].append(item)
        if not dtypes and not ttypes:
            strata["negative"].append(item)
    chosen, seen = [], set()
    for s, items in sorted(strata.items()):
        k = a.negatives if s == "negative" else a.per_stratum
        for it in rnd.sample(items, min(k, len(items))):
            if it["sentence"] not in seen:
                seen.add(it["sentence"]); chosen.append(dict(it, stratum=s))
    for path in a.indiccorp:                       # reservoir sample of raw IndicCorp lines
        res, n = [], 0
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not (5 <= len(line.split()) <= 60):
                    continue
                n += 1
                if len(res) < a.indiccorp_n:
                    res.append(line)
                elif rnd.random() < a.indiccorp_n / n:
                    res[rnd.randrange(a.indiccorp_n)] = line
        for line in res:
            dets = detect_all(line)
            chosen.append({"source": "IndicCorp", "stratum": "random", "sentence": line,
                           "detector_types": ";".join(sorted({d.type for d in dets})),
                           "detector_subtypes": ";".join(sorted({f"{d.type}/{d.subtype}" for d in dets})), "treebank_types": ""})
    rnd.shuffle(chosen)
    for i, it in enumerate(chosen):
        it["item_id"] = f"H{i:04d}"
    with open("sample_key.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["item_id", "source", "stratum", "sentence", "detector_types", "detector_subtypes", "treebank_types"])
        w.writeheader(); [w.writerow({k: it[k] for k in w.fieldnames}) for it in chosen]
    for who in ("A", "B"):
        with open(f"annotator_{who}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["item_id", "sentence"] + COLS)
            for it in chosen:
                w.writerow([it["item_id"], it["sentence"]] + [""] * len(COLS))
    print(f"{len(chosen)} items; strata:", {s: min(len(v), a.negatives if s == 'negative' else a.per_stratum) for s, v in strata.items()})


if __name__ == "__main__":
    main()
