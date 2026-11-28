# Numerical audit

70 of 70 checks passed.

| check | result | detail |
|---|---|---|
| HDTB sentences = 16,649 | pass | files: 16649 |
| HDTB tokens = 351,704 | pass | files: 351704 |
| 781/16,649 = 4.69% | pass | 4.6910% |
| Wilson CI of 4.69% | pass | 4.38--5.02 |
| 34,009,385/293,577,287 = 11.58% | pass | 11.5845% (sentence/token totals taken from the run report; recomputation needs the raw files) |
| rate per 1,000: GAPPING_BACKWARD | pass | 28.811 |
| rate per 1,000: COPULA_OMISSION | pass | 28.241 |
| rate per 1,000: PRO_DROP_SUBJECT | pass | 22.696 |
| rate per 1,000: NP_ELLIPSIS | pass | 20.202 |
| rate per 1,000: IMPERATIVE_NULL_SUBJECT | pass | 5.327 |
| rate per 1,000: VERB_STRANDING | pass | 4.503 |
| rate per 1,000: GAPPING_FORWARD | pass | 3.961 |
| rate per 1,000: CONJ_REDUCTION | pass | 2.978 |
| rate per 1,000: NULL_OBJECT | pass | 2.584 |
| rate per 1,000: STRIPPING | pass | 0.875 |
| rate per 1,000: SLUICING | pass | 0.436 |
| rate per 1,000: COMPARATIVE_ELLIPSIS | pass | 0.173 |
| rate per 1,000: FRAGMENT_ANSWER | pass | 0.076 |
| type counts overlap (sum > unique) | pass | sum 35,482,619 vs unique 34,009,385 |
| precision/CI COPULA_OMISSION/headline_telegraphic (n=75) | pass | 0.000 [0.000, 0.049] |
| precision/CI COPULA_OMISSION/under_negation (n=4) | pass | 0.000 [0.000, 0.490] |
| precision/CI IMPERATIVE_NULL_SUBJECT/familiar_तुम (n=30) | pass | 0.367 [0.219, 0.545] |
| precision/CI IMPERATIVE_NULL_SUBJECT/honorific_आप (n=23) | pass | 0.435 [0.256, 0.632] |
| precision/CI NP_ELLIPSIS/adjective_stranded (n=5) | pass | 1.000 [0.566, 1.000] |
| precision/CI NP_ELLIPSIS/quantifier_stranded (n=74) | pass | 0.986 [0.927, 0.998] |
| precision/CI NP_ELLIPSIS/वाला_headless_participial (n=142) | pass | 0.669 [0.588, 0.741] |
| precision/CI NP_ELLIPSIS/वाला_other (n=20) | pass | 0.950 [0.764, 0.991] |
| precision/CI NULL_OBJECT/default_agreement (n=25) | pass | 0.000 [0.000, 0.133] |
| precision/CI NULL_OBJECT/feminine_agreement_with_silent_object (n=5) | pass | 0.000 [0.000, 0.434] |
| precision/CI NULL_OBJECT/plural_agreement_with_silent_object (n=1) | pass | 0.000 [0.000, 0.793] |
| precision/CI PRO_DROP_SUBJECT/1sg_discourse (n=41) | pass | 0.049 [0.013, 0.161] |
| precision/CI PRO_DROP_SUBJECT/1sg_shared_antecedent (n=16) | pass | 0.938 [0.717, 0.989] |
| precision/CI PRO_DROP_SUBJECT/2fam_discourse (n=252) | pass | 0.000 [0.000, 0.015] |
| adjusted count NULL_OBJECT uses only n>=15 subtypes | pass | recomputed 0 vs table 0; excluded small subtypes: feminine_agreement_with_silent_object, plural_agreement_with_silent_object |
| adjusted count IMPERATIVE_NULL_SUBJECT uses only n>=15 subtypes | pass | recomputed 685,669 vs table 685,669; excluded small subtypes: none |
| adjusted count NP_ELLIPSIS uses only n>=15 subtypes | pass | recomputed 4,959,667 vs table 4,959,667; excluded small subtypes: adjective_stranded |
| adjusted count PRO_DROP_SUBJECT uses only n>=15 subtypes | pass | recomputed 453,253 vs table 453,253; excluded small subtypes: none |
| copula omission not adjusted | pass |  |
| Table 7 PRO_DROP_SUBJECT | pass | TP=8 FP=294 FN=484 P=0.026 R=0.016 F1=0.020 |
| Table 7 IMPERATIVE_NULL_SUBJECT | pass | TP=3 FP=47 FN=0 P=0.060 R=1.000 F1=0.113 |
| Table 7 CONJ_REDUCTION | pass | TP=8 FP=20 FN=230 P=0.286 R=0.034 F1=0.060 |
| Table 7 NULL_OBJECT | pass | TP=0 FP=31 FN=11 P=0.000 R=0.000 F1=0.000 |
| Table 7 NP_ELLIPSIS | pass | TP=1 FP=238 FN=55 P=0.004 R=0.018 F1=0.007 |
| Table 7 SLUICING | pass | TP=0 FP=1 FN=1 P=0.000 R=0.000 F1=0.000 |
| person split 276/193/23 of 492 | pass |  |
| 4.7% / 56.1% / 39.2% | pass |  |
| 98.6% stranded quantifiers | pass | 73/74 |
| 0/252 second-person | pass |  |
| 0/25 default agreement | pass |  |
| backward:forward about 7:1 (IndicCorp) | pass | 7.27 |
| backward:forward 8.5:1 (HDTB) | pass |  |
| detector subject rate on HDTB 18.14 | pass |  |
| overall ratio about 1.5 | pass | 1.46 |
| 49.3% negation in stripping | pass |  |
| 28.4% indefinite in sluicing | pass |  |
| 22.8% negative-stripping subtype | pass | 22.84 |
| about 20% correlate-requiring sluicing subtype | pass | 19.7 |
| long-sentence odds ratios 4.2-6.1 (gapping, verb stranding) | pass | GAPPING_BACKWARD:4.16, VERB_STRANDING:6.13, GAPPING_FORWARD:4.82 |
| comparative x focus particle 5.6 | pass |  |
| 483 false detections classified | pass |  |
| 31 null-object errors = 18 + 7 + 6 | pass |  |
| annotation sample 613 items, 150 negatives | pass |  |
| 72 regression effects | pass |  |
| annotator scored all dev tokens | pass | log 35217, file 35217 |
| annotator scored all test tokens | pass | log 35430, file 35430 |
| annotator test UPOS = 94.42 in table and macro | pass |  |
| annotator test UFeats = 86.95 in table and macro | pass |  |
| annotator test Lemma = 95.65 in table and macro | pass |  |
| annotator test UAS = 86.20 in table and macro | pass |  |
| annotator test LAS = 81.16 in table and macro | pass |  |
