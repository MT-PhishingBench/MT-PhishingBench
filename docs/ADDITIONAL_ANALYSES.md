## Human Validation of Benchmark Labels

To assess the labels produced by the generation pipeline, three annotators (H1–H3) independently labeled 30 simulated conversations (532 utterances) covering all six identity/goal categories and all three outcomes. Annotators were blind to the generation labels and to each other's judgments; unsure responses were excluded, without adjudication.

**Table 3.** Human validation on 30 simulated conversations independently labeled by three annotators (H1–H3). B–H*i*: agreement between generation-pipeline labels and annotator *i*; H–H: inter-annotator agreement (Fleiss' κ; mean pairwise F1 for techniques).

| Annotation | Metric | B–H1 | B–H2 | B–H3 | H–H |
|---|:---:|:---:|:---:|:---:|:---:|
| Fraud type | κ | 0.956 | 0.865 | 0.912 | 0.881 |
| Outcome | κ | 0.613 | 0.680 | 0.591 | 0.477 |
| Progression stage | κ | 0.733 | 0.698 | 0.688 | 0.724 |
| Persuasion technique | F1 | 0.462 | 0.422 | 0.545 | 0.648 |
| Intervention point | κ | 0.321 | 0.376 | 0.359 | 0.409 |

Fraud-type agreement is high (benchmark–human Cohen's κ ≥ 0.86; Fleiss' κ: 0.88), and progression-stage agreement is substantial (κ: 0.69–0.73; Fleiss' κ: 0.72), while outcome agreement is moderate (κ: 0.59–0.68; Fleiss' κ: 0.48). Persuasion labels exhibit lower agreement (benchmark–human F1: 0.42–0.55; mean pairwise human–human F1: 0.65), suggesting that technique labels should be interpreted as reference annotations rather than exhaustive gold labels. This label ambiguity may also account for part of the low Task 3 scores reported in the paper. Intervention-point agreement is also relatively low (benchmark–human κ: 0.32–0.38; Fleiss' κ: 0.41), despite raw agreement exceeding 93%. The sparsity of decisive utterances (28 of 532 in the benchmark labels) may contribute to this discrepancy. The ambiguity in intervention timing further motivates timing-aware rather than exact-match evaluation.

## Prompt Sensitivity

We examine whether benchmark performance is sensitive to semantically equivalent prompt formulations. We reformulate the same expert guidance as *direct instructions*, *concise declarative sentences*, and *ordered checklists*, and *additionally vary its position* in the system prompt, while keeping the dialogue input, output schema, decoding configuration, and scorer unchanged. Figure below shows the mean task scores (a) and their maximum–minimum ranges (b). Task 2 exhibits the largest variation, reaching **12.1 percentage points**, whereas Task 4 changes by only 0.1 percentage points. Fraud-type classification is prompt-sensitive because it must resolve competing cues among institution names, financial products, operational methods and the underlying fraud objective, whereas intervention decisions rely on explicit actionable-risk signals such as transfer requests or remote-access installation.


![Figure 4. Mean task scores by prompt formulation and the score range for each task.](../figure-4-prompt-sensitivity.png)

## Discussion

We conduct our main experiments on the English version to make the results directly comparable with English-language benchmarks
and accessible to the international research community; because
the translated conversations themselves are released, the results
can be reproduced without re-translation. Evaluating the same
models on the original Korean conversations yields consistent
trends—the model ranking is preserved (see the link in Section 1)—although
translation may soften culture-specific cues such as honorifics
and institution names.

Release of real financial fraud conversations is constrained by privacy concerns, inconsistent recording quality, and the lack of fine-grained annotations. Controlled simulation enables systematic coverage of rare fraud types, unsuccessful attempts, vulnerable victims, and multiple intervention points under a reproducible design matrix. We mitigate the attendant validity risks through real-data distributional anchors, hidden victim profiles, and hard negatives. Because the simulated dialogues were generated with a Claude-family model, Claude-family models under evaluation may benefit from stylistic familiarity; the human validation above (Table 3) mitigates this for label quality, and cross-generator replication is left to future work. In addition, our primary metrics, F₂ and asymmetric timing, prioritize missed fraud and delayed intervention over false alarms, reflecting the operational objectives of financial fraud prevention. However, excessive false positives may increase alert fatigue and reduce user trust. Our released scorer additionally computes precision, FPR, F₁, and raw timing error to support alternative deployment objectives. The discrepancy between asymmetric and symmetric timing further illustrates that early intervention and precise intervention timing represent different optimization goals.
