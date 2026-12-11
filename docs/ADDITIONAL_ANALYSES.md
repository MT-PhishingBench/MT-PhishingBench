## Prompt Sensitivity

We examine whether benchmark performance is sensitive to semantically equivalent prompt formulations. We reformulate the same expert guidance as *direct instructions*, *concise declarative sentences*, and *ordered checklists*, and *additionally vary its position* in the system prompt, while keeping the dialogue input, output schema, decoding configuration, and scorer unchanged. Figure below shows the mean task scores (a) and their maximum–minimum ranges (b). Task 2 exhibits the largest variation, reaching **12.1 percentage points**, whereas Task 4 changes by only 0.1 percentage points. Fraud-type classification is prompt-sensitive because it must resolve competing cues among institution names, financial products, operational methods and the underlying fraud objective, whereas intervention decisions rely on explicit actionable-risk signals such as transfer requests or remote-access installation.


![Figure 4. Mean task scores by prompt formulation and the score range for each task.](../figure-4-prompt-sensitivity.png)

# Discussion

We conduct our main experiments on the English version to make the results directly comparable with English-language benchmarks
and accessible to the international research community; because
the translated conversations themselves are released, the results
can be reproduced without re-translation. Although the Korean
comparison at the link in Section 1 shows consistent trends,
translation may soften culture-specific cues such as honorifics
and institution names.

We conduct our main experiments on the English version to make
the results directly comparable with English-language benchmarks
and accessible to the international research community; because
the translated conversations themselves are released, the results
can be reproduced without re-translation. Evaluating the same
models on the original Korean conversations yields consistent
trends—the model ranking is preserved—indicating that our findings are not an artifact of translation (see the link in Section 1).

Release of real financial fraud conversations is constrained by privacy concerns, inconsistent recording quality, and the lack of fine-grained annotations. Controlled simulation enables systematic coverage of rare fraud types, unsuccessful attempts, vulnerable victims, and multiple intervention points under a reproducible design matrix. We mitigate the attendant validity risks through real-data distributional anchors, hidden victim profiles, and hard negatives. Because the simulated dialogues were generated with a Claude-family model, Claude-family evaluators may benefit from stylistic familiarity; the human-validated subset (Table 2) mitigates this for label quality, and cross-generator replication is left to future work. In addition, our primary metrics, F₂ and asymmetric timing, prioritize missed fraud and delayed intervention over false alarms, reflecting the operational objectives of financial fraud prevention. However, excessive false positives may increase alert fatigue and reduce user trust. Our released scorer additionally computes precision, FPR, F₁, and raw timing error to support alternative deployment objectives. The discrepancy between asymmetric and symmetric timing further illustrates that early intervention and precise intervention timing represent different optimization goals.
