#!/usr/bin/env python
"""Parse the IndicCorp v2 Hindi analysis report (REPORT.md of the heuristic run) into CSV files."""
import json
import os
import re
import sys

import pandas as pd


def md_tables(text):
    """Yield (heading, DataFrame) for every markdown table, with the nearest preceding heading."""
    lines = text.splitlines()
    heading, i = "", 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("#"):
            heading = ln.lstrip("# ").strip()
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[-| ]+\|$", lines[i + 1].strip()):
            hdr = [c.strip() for c in ln.strip().strip("|").split("|")]
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                cells = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                if len(cells) == len(hdr):
                    rows.append(cells)
                j += 1
            yield heading, pd.DataFrame(rows, columns=hdr)
            i = j
            continue
        i += 1


def main(path, out):
    os.makedirs(out, exist_ok=True)
    text = open(path, encoding="utf-8").read().replace("P(cue|type)", "P(cue_type)").replace("P(cue|rest)", "P(cue_rest)")
    m = re.search(r"Sentences analysed: \*\*([\d,]+)\*\*\s+\(tokens: ([\d,]+)\)", text)
    e = re.search(r"at least one ellipsis candidate: \*\*([\d,]+)\*\* \(([\d.]+)%\)", text)
    l = re.search(r"Mean length - ellipsis: ([\d.]+) tokens, no ellipsis: ([\d.]+)", text)
    f = re.search(r"Families \(sentences\): (\{.*\})", text)
    sil = re.search(r"Silhouette scores by k: (\{.*\})", text)
    summary = {"n_sentences": int(m.group(1).replace(",", "")), "n_tokens": int(m.group(2).replace(",", "")),
               "n_ellipsis": int(e.group(1).replace(",", "")), "ellipsis_pct": float(e.group(2)),
               "len_ellipsis": float(l.group(1)), "len_no_ellipsis": float(l.group(2)),
               "families": eval(f.group(1)), "silhouette": {int(k): v for k, v in eval(sil.group(1)).items()}}
    json.dump(summary, open(os.path.join(out, "indic_summary.json"), "w"), indent=1)
    cues = []
    for h, df in md_tables(text):
        cols = list(df.columns)
        if cols[:3] == ["type", "family", "sentences"]:
            df.to_csv(os.path.join(out, "indic_types.csv"), index=False)
        elif cols == ["type", "subtype", "instances"]:
            df.to_csv(os.path.join(out, "indic_subtypes.csv"), index=False)
        elif cols[:2] == ["cue", "P(cue_type)"]:
            t = h.split()[0]
            df.insert(0, "type", t)
            cues.append(df)
        elif cols[:3] == ["cluster", "size", "share"]:
            df.to_csv(os.path.join(out, "indic_clusters.csv"), index=False)
        elif cols[:3] == ["type", "subcluster", "size"]:
            df.to_csv(os.path.join(out, "indic_subclusters.csv"), index=False)
        elif cols[:3] == ["topic", "size", "ellipsis_rate"]:
            df.to_csv(os.path.join(out, "indic_topics.csv"), index=False)
    pd.concat(cues).to_csv(os.path.join(out, "indic_cues.csv"), index=False)
    # example sentences per type
    ex = {}
    for blk in re.split(r"\n### ", text):
        name = blk.split()[0] if blk else ""
        if "Examples:" in blk:
            ex[name] = re.findall(r"^- (.+?)\s*$", blk.split("Examples:")[1], re.M)[:5]
    json.dump(ex, open(os.path.join(out, "indic_examples.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "silhouette"}, indent=1))
    print(sorted(os.listdir(out)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "data")
