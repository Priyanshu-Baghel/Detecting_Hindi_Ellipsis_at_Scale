# Manual annotation of Hindi ellipsis — guidelines

These guidelines are for the manual evaluation set requested by the reviewers (Experiment A, and Experiment C if
IndicCorp lines are added). The aim is to decide, **for each sentence on its own**, whether it contains ellipsis:
material that is understood but not pronounced. Two qualified annotators, ideally native speakers of Hindi with
training in linguistics, work independently. A third person adjudicates disagreements.

## Files
| file | who sees it |
|---|---|
| `annotator_A.csv`, `annotator_B.csv` | one per annotator; sentences only, in shuffled order |
| `sample_key.csv` | **adjudicator / analyst only**: source, sampling stratum, detector output and treebank-derived labels |
| `score.py` | computes agreement and, after adjudication, precision / recall / F1 |

Annotators must **not** see `sample_key.csv`, the detector output or the treebank labels. Knowing them would bias the
judgements.

## What counts as ellipsis
Mark `has_ellipsis = yes` only if you can state the missing material, e.g. *[मैं] कल बाज़ार जाऊँगा*. The material must
be recoverable from (a) verb agreement, (b) a parallel clause in the same sentence, (c) the preceding discourse, or
(d) the situation (e.g. headlines, instructions). Use `unsure` sparingly and explain why in `notes`.

**Not ellipsis** (mark `no`):
- impersonal or experiencer constructions with no subject slot to fill (*मुझे लगता है*, *बारिश हो रही है*);
- passives without an agent;
- infinitival and participial clauses whose subject is controlled by the matrix clause;
- ordinary coordination of noun phrases before one overt verb (*राम और सीता ने चाय पी*). This is **not**
  backward gapping;
- noun–verb complex predicates (*फायरिंग की*, *इनकार किया*). The noun is part of the predicate, so its presence does
  not create a missing object;
- objects that are present but scrambled to the left of the subject (*रोटी उसने खा ली*);
- titles, lists and table fragments that are not clauses.

## Types (use these labels in `types`, separated by `;`)
| label | test | example |
|---|---|---|
| `PRO_DROP_SUBJECT` | finite clause, subject understood, not shared with a coordinated clause | ∅ फिर पत्रकारिता शुरू कर दी |
| `IMPERATIVE_NULL_SUBJECT` | imperative or polite request without an addressee subject | ∅ कृपया यहाँ बैठिए |
| `CONJ_REDUCTION` | second (or later) conjunct shares the subject of the first | पुलिस ने गैस छोड़ी और ∅ फायरिंग की |
| `NULL_OBJECT` | transitive verb whose object is understood | उसने ∅ खा ली |
| `GAPPING_FORWARD` | verb present in the first conjunct, missing in a later one with its own arguments | राम ने चाय पी और सीता ने कॉफ़ी ∅ |
| `GAPPING_BACKWARD` | verb missing in an earlier conjunct, present only in the last | राम ने चाय ∅ और सीता ने कॉफ़ी पी |
| `STRIPPING` | a single remnant + भी / ही / नहीं stands for a whole clause | … और सीता ने भी ∅ |
| `VERB_STRANDING` | verb repeated, its arguments missing | … और सीता ने भी ∅ पढ़ी |
| `SLUICING` | wh-word stands for a whole question | … पता नहीं कौन/किसने ∅ |
| `COMPARATIVE_ELLIPSIS` | material missing in a comparative/correlative clause | जो जितना ∅ बचाएगा … |
| `NP_ELLIPSIS` | modifier, quantifier, numeral or वाला phrase without its noun | इनमें से अधिकतर ∅ बेलदार हैं |
| `COPULA_OMISSION` | nominal or locative predicate without है/था | मंत्री जी कार्यालय में नहीं ∅ |
| `FRAGMENT_ANSWER` | answer fragment standing for a full clause | हाँ, कल सुबह ∅ |

A sentence can carry several labels. In `omitted material`, write the reconstruction for each label in order
(e.g. `PRO_DROP_SUBJECT: वह; NP_ELLIPSIS: लोग`). In `recovered from`, write one of `agreement`,
`parallel clause`, `discourse` or `situation` for each label.

## Procedure
1. **Pilot:** both annotators label the same 50 items. Discuss disagreements and clarify these guidelines (record every
   change in `CHANGELOG` below). The pilot items are re-labelled afterwards and not used for reporting.
2. **Main round:** independent annotation of all items; no discussion between annotators.
3. **Agreement:** `python score.py sample_key.csv annotator_A.csv annotator_B.csv` reports Cohen's kappa for
   `has_ellipsis` and for each type.
4. **Adjudication:** the adjudicator resolves every disagreement and writes the final labels to `adjudicated.csv`
   (same columns), recording the reason for each decision in `notes`.
5. **Evaluation:** `python score.py sample_key.csv annotator_A.csv annotator_B.csv adjudicated.csv` gives precision,
   recall and F1 with 95% Wilson intervals for the cue detector **and** for the treebank-derived labels, separately
   for HDTB and IndicCorp items.

## What to report in the paper
- number and background of annotators; guideline version; number of items per stratum and source;
- kappa for `has_ellipsis` and per type (with n); the adjudication procedure;
- detector and treebank-label precision / recall / F1 per type with intervals;
- the stratum sampling fractions used to weight recall back to the population, since the sample over-represents
  positives;
- the most frequent false-positive and false-negative patterns, grouped by linguistic cause.

## Sample in this folder
`make_sample.py` drew 613 HDTB sentences: up to 40 per detector type, up to 40 per treebank-derived type, and 150
sentences that are negative under both, so that false negatives can be estimated. Use `--indiccorp hi-*.txt` to add a
random sample of IndicCorp lines for the cross-genre comparison.

## CHANGELOG
- v1.0 — initial version.
