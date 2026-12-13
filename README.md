# MT-PhishingBench

MT-PhishingBench is a Korean–English benchmark for turn-level evaluation of conversational
financial phishing. It covers detection, hierarchical fraud-type classification, stage and
persuasion technique recognition, and intervention timing.

> For detection and defense research only.

## Dataset

The phishing files contain simulated dialogues and transcripts of real calls from Korea’s
Financial Supervisory Service (FSS). AI Hub financial consultations and simulated everyday dialogues are distributed
separately.

- **[`dataset/MT-PhishingBench.jsonl`](dataset/MT-PhishingBench.jsonl)** — one line = one
  conversation (standard loading format)
- **[`dataset/MT-PhishingBench.json`](dataset/MT-PhishingBench.json)** — the same conversations with metadata and schema

| Item | Value |
|---|---|
| Phishing file | **2,170** (2,000 simulated and 170 real FSS transcripts) |
| Phishing file split | 1,738 train / 432 test |
| Fraud type | T1 527 · T3 481 · T5 402 · T4 241 · T2 187 · T7 162 · FSS 170 |
| Mean turns per simulated phishing dialogue | 17.1 |
| Simulated phishing labels | Per turn — stage, persuasion techniques, intervention point. Per dialogue — fraud type, outcome, persona. |
| Simulated phishing label review (36 dialogues) | Stage 95.9% · Techniques 95.5% · Outcome 100% · Intervention point 88.9% |
| Simulated phishing outcomes | success 781 · terminated early 638 · attempt failed 581 |

The two normal subsets contain 2,170 financial consultations and 1,000 everyday dialogues.
Of 5,340 conversations per language, **5,310** have at least four turns (2,141 phishing and
3,169 normal). The training split has 4,270 conversations. The **1,040 test conversations**
contain 22,901 turns. See the [dataset guide](dataset/README.md).

## Methodological Grounding

| Axis | Grounding |
|---|---|
| Fraud-type taxonomy T1–T9 | Korean financial fraud taxonomy (ASAP) |
| Progression stage (contact→deception→compliance→extraction) | Crime Script Analysis (Cornish 1994) + scam compliance (Whitty 2013) |
| Persuasion techniques (authority, urgency, fear, isolation, rapport-building, compliance-inducing, social proof) | Cialdini / Stajano-Wilson (CACM 2011) / Ferreira et al. (2015) |
| Synthesis methods | Self-Instruct · SODA · CAMEL · Generative Agents · Generator-Critic |
| Models | Claude Opus 4.8 (phishing simulation) · Claude Sonnet 5 (everyday dialogue generation) · `gpt-5.6-sol` (independent review, as reported in the paper) |
| Personas | Nemotron-Personas-Korea (CC BY 4.0) |
| Evaluation/documentation | G-Eval · Datasheets for Datasets |

Task 2 assigns each simulated phishing dialogue to one of 59 leaf classes under T1–T5 and T7.
T6, T8 and T9 are auxiliary tags.
See the [methodology](docs/METHODOLOGY.md) and [references](docs/REFERENCES.md).

See the [scoring guide](benchmarking/README.md) for the input format and command to score model responses.

**Paper** — *Beyond Detection: A Turn-Level Benchmark for LLM Understanding of Conversational Financial Phishing*


## Evaluation Setup

The paper reports results on the held-out test split: **1,040 conversations** (426 phishing ·
434 financial consultation · 180 everyday) with **22,901 checkpoints**. At each checkpoint the
model receives only the observed prefix; its previous predictions are not carried forward.

| Item | Setting |
|---|---|
| Models | Commercial (via APIs): GPT-5 · Gemini-Pro · Claude-4 Sonnet · GPT-3.5. Open-weight (local): Qwen3-32B · DeepSeek-R1-32B · Gemma3-27B · Llama3.1-8B |
| Prompting | Identical English instruction prompt and settings for every model; no fine-tuning |
| Language | Main results use the English test split. The same models were also evaluated on the original Korean conversations; the model ranking is preserved. |
| Open-weight serving | Ollama on a workstation with 2× NVIDIA A100 (80GB), AMD EPYC-class CPUs and 512GB RAM |
| Finance-specific LLMs | FinMA and FinGPT averaged 20% or less on our tasks and are not included in the main results |

### Metrics

| Task | Metric | Scored on |
|---|---|---|
| 1. Detection | F₂ at the final checkpoint | All test conversations |
| 2. Fraud type | Hierarchical F-score at the final checkpoint (a correct ancestor earns partial credit) | Phishing conversations correctly detected at the final checkpoint that have the required annotations |
| 3. Stage & persuasion | Example-based F₁ for persuasion techniques, averaged over annotated turns | Same as Task 2 |
| 4. Intervention timing | First intervention scored against the annotated reference window with a pinball-loss–based score (τ = 0.9). Late interventions are penalized more than early ones; a missed intervention scores zero. | Same as Task 2 |

See the [scoring guide](benchmarking/README.md) for full scoring definitions, the input format and the command to score model responses.


## Repository Structure
```
dataset/                      # Phishing, consultation and everyday dialogue files in Korean and English
knowledge_base/               # [A] T1–T9 ontology · persuasion techniques · progression stages
data_pipeline/
  fss_voice/                  # FSS post text and audio transcription (170 dialogues)
  personas/                   # 750 Nemotron vulnerability-group personas
  generation/                 # design matrix (2,000 cells) · synthesis · label verification · report generation
prompts/                      # Expert guidance for RQ2
benchmarking/                 # Scorer for Tasks 1–4
docs/                         # METHODOLOGY.md · REFERENCES.md · dataset report
```

## Dataset Construction
```
[A] Knowledge base (T1–T9 · stages · techniques) + real-data grounding (170 FSS transcripts + statistics)
[B] Personas (750 = 5 vulnerability groups × 150) → design matrix (2,000 cells: type × persona × outcome × difficulty × channel)
[C][D] Multi-agent synthesis (Claude Opus 4.8 · domain-knowledge prompting · meta-awareness blocking · outcome control)
[E] Label validation: structural checks (2,000 dialogues), independent LLM review (36), human annotation (30)
[F] Combine the three files per language and retain dialogues with at least four turns
```

## License
- **Code:** MIT License.
- **Dataset:** CC BY-NC 4.0, for non-commercial fraud detection and defense research only.
  Use for generating or improving fraud and phishing attacks is prohibited.
- **Third-party data** keeps its original terms and is not covered by the licenses above:
  - Nemotron-Personas-Korea (NVIDIA): CC BY 4.0
  - FSS phishing transcripts: copyright remains with the Financial Supervisory Service
  - AI Hub consultation dialogues: subject to AI Hub terms of use




## Ethics
The release contains text only. Financial consultations have personal information masked.
FSS recordings are excluded. See [Ethics and Documentation](docs/METHODOLOGY.md#11-ethics-and-documentation).
