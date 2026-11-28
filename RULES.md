# Detector rules: 13 types, 34 subtypes

Source: `hindi_ellipsis/legacy/rules.py` with word lists in `legacy/lexicon.py` (package `hindi-ellipsis`). Its logic is
identical to the `detectors.py` module that produced the IndicCorp v2 results; only the module docstring differs. The
rules were fixed before the treebank validation and were not changed afterwards.

**Preprocessing:**
- NFC normalisation and removal of zero-width spaces.
- Sentence split after `। ॥ ? ! |` and at line breaks.
- Tokens are matched by
  `[ऀ-ॣ०-ॿ‌‍]+ | [A-Za-z]+ | \d+([.,]\d+)* | [^\s]`, i.e. Devanagari words, Latin words,
  numbers and single punctuation marks.
- Sentences are kept if they have 2–80 tokens and at least 60% Devanagari characters.

**Segmentation and verb recognition** (`segment`, `verb_mask`):
- Clauses are split at coordinators and punctuation.
- Noun-phrase chunks end at a postposition.
- Verbs are recognised from auxiliaries, light verbs and inflectional endings.

**Confidence:** the confidences are fixed numbers set by hand. They are not calibrated and are not used in any estimate in the
paper.

| type | subtype | function | condition (abridged) | conf. |
|---|---|---|---|---|
| Subject omission | `1sg_discourse` | `detect_pro_drop` | 1SG ending (हूँ, -ऊँगा/-ूँगी …) in a clause with no मैं/मैंने/मुझे anywhere in the sentence | 0.85 |
| Subject omission | `1sg_shared_antecedent` | `detect_pro_drop` | as above, but मैं etc. occurs in another clause of the sentence | 0.70 |
| Subject omission | `2fam_discourse` | `detect_pro_drop` | ending -ोगे/-ोगी (or clause-final हो after -ते/-ती) and no तुम/तू in the clause | 0.70 |
| Imperative null subject | `honorific_आप` | `detect_imperative` | clause-final polite imperative (-िए, -इए, -िएगा …) and no 2nd-person pronoun | 0.75 |
| Imperative null subject | `familiar_तुम` | `detect_imperative` | clause-final familiar imperative from a closed list and no 2nd-person pronoun | 0.60 |
| Null object | `feminine_agreement_with_silent_object` | `detect_null_object` | ergative ने clause, one NP chunk (the subject), no कि complement or speech verb, verb ends in -ी/-ीं | 0.75 |
| Null object | `plural_agreement_with_silent_object` | `detect_null_object` | as above, verb ends in -े | 0.70 |
| Null object | `default_agreement` | `detect_null_object` | as above, verb in masculine singular | 0.55 |
| Gapping (forward) | `plain` | `detect_coordination` | first conjunct ends in a verb; final conjunct verbless with ≥2 chunks | 0.85 / 0.60 |
| Gapping (forward) | `with_particle` | `detect_coordination` | as above, last word भी/ही/तो/नहीं | 0.85 / 0.60 |
| Gapping (backward) | `verb_final_conjunct` | `detect_coordination` | first conjunct verbless with ≥2 chunks and a case marker or ने; next conjunct verb-final | 0.80 / 0.50 |
| Stripping | `additive_भी`, `exclusive_ही`, `contrastive_तो`, `negative_नहीं` | `detect_coordination` | verbless final conjunct with one chunk ending in the particle | 0.80 |
| Stripping | `alternative_question_या` | `detect_coordination` | या/अथवा + one chunk, question mark | 0.60 |
| Stripping | `contrastive_bare` | `detect_coordination` | लेकिन/पर/मगर/… + ≤3 content words, no verb | 0.45 |
| Verb stranding | `with_भी`, `plain` | `detect_coordination` | both conjuncts verbal, verb repeated, second conjunct has one chunk | 0.70 / 0.50 |
| Conjunction reduction | `shared_subject` | `detect_coordination` | both conjuncts verb-final, no ergative/pronoun/bare subject in the second, ≤6 content words | 0.65 |
| Sluicing | `embedded_uncertainty` | `detect_sluicing` | clause ends in a wh-word (optionally + case/particle) with no verb after it; uncertainty phrase (पता नहीं …) | 0.80 |
| Sluicing | `matrix_with_correlate` | `detect_sluicing` | as above without an uncertainty phrase, indefinite correlate (कोई, किसी …) present | 0.65 |
| Sluicing | `wh_fragment_question`, `why_not` | `detect_sluicing` | ≤2 content words ending in a wh-word, question mark (क्यों + negation → `why_not`) | 0.50 |
| Comparative | `correlative_उतना_verbless` | `detect_comparative` | जितना…उतना with a verbless उतना-part | 0.70 |
| Comparative | `correlative_जितना` | `detect_comparative` | जितना-segment without its own verb, matrix has a verb | 0.55 |
| NP ellipsis | `वाला_modifier_stranded` | `detect_np_ellipsis` | वाला/वाली/वाले after an adjective, demonstrative or genitive, not followed by a noun | 0.80 |
| NP ellipsis | `वाला_headless_participial` | `detect_np_ellipsis` | वाला after an infinitive in -ने, not followed by a noun | 0.60 |
| NP ellipsis | `वाला_other` | `detect_np_ellipsis` | other वाला not followed by a noun | 0.50 |
| NP ellipsis | `quantifier_stranded` | `detect_np_ellipsis` | pronominal quantifier (दोनों, सभी …) directly followed by a postposition | 0.60 |
| NP ellipsis | `adjective_stranded` | `detect_np_ellipsis` | inflected adjective directly followed by a postposition | 0.55 |
| Copula omission | `under_negation` | `detect_copula_omission` | ≥3 content words, no verb, not a question, ends in नहीं | 0.60 |
| Copula omission | `headline_telegraphic` | `detect_copula_omission` | ≥3 and ≤12 content words, no verb, a case marker, no coordinator | 0.35 |
| Fragment answer | `yes_no_plus_fragment` | `detect_fragment_answer` | 2–5 content words starting with हाँ/नहीं/जी …, no verb | 0.50 |

Where two confidences are given, the higher one applies when both conjuncts contain an ergative ने (gapping) or the
particle भी (verb stranding).
