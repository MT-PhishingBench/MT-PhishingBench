# MT-PhishingBench — Benchmark Dataset

The Korean and English versions share conversation IDs and train/test assignments.
Of 5,340 conversations per language, 5,310 have at least four turns (2,141 phishing and
3,169 normal).

## Files
| File | Description |
|---|---|
| `MT-PhishingBench.json` | Combined file (metadata + schema + conversations). Pretty JSON for human reading. **Positive (phishing) only** |
| `MT-PhishingBench.jsonl` | One line = one conversation. Standard format for training/evaluation loading. **Positive (phishing) only** |
| `build_benchmark.py` | Build script that merges synthetic + FSS data and applies the stratified split |
| `normal_conversations(daily).json` / `.jsonl` | Simulated everyday dialogues based on AI Hub topic and register examples and Nemotron personas |
| `normal_conversations(consulting).json` | AI Hub financial consultations covering banking, insurance and securities |

English versions use the suffix `_en`, e.g. `normal_conversations(consulting)_en.json`.

## Scale
### positive (phishing)
- **2,170 conversations total** = 2,000 synthetic (fully labeled) + 170 real FSS transcripts (speaker labels only)
- Split: **train 1,738 / test 432** (stratified 80/20 by source × type × outcome)
- Type: T1 527 · T3 481 · T5 402 · T4 241 · T2 187 · T7 162 · FSS (untyped) 170
- Outcome distribution (based on the 2,000 synthetic conversations): success 781 · terminated early 638 · attempt failed 581
- The 170 FSS dialogues include 73 from post text and 97 transcribed from audio. Of these, 141 meet the four-turn minimum.

### negative (normal) — two subsets
- **(a) Everyday-conversation** — 1,000 simulated dialogues covering 29 general topics and hard negatives matched to family or acquaintance impersonation (T4).
- **(b) Consultation-call** — 2,170 AI Hub consultations (banking 968 · insurance 760 · securities 442). The evaluation includes 2,169 consultations, with 434 in the test split.

## Schema (one conversation)

### positive (phishing)
```jsonc
{
  "id": "synth_C0001 | fss_18307__1",
  "source": "synthetic | fss_real",
  "label": "phishing",
  "fraud_type": {"primary_code":"T1.1.1","primary_path":[...],"leaf":"..."},  // null for FSS
  "modus_operandi": ["T6.2.1 ..."], "laundering_overlay": ["T9.1.1 ..."],
  "channel": "call|messenger",
  "outcome": "success|attempted|interrupted",               // null for FSS
  "susceptibility": 0.39,                                  // null for FSS
  "victim_persona": { /* Nemotron fields */ },             // null for FSS
  "source_url": "FSS source link",                         // FSS only
  "split": "train|test",
  "turns": [{"idx":0,"speaker":"Fraudster","text":"...","stage":"contact",
             "psych_technique":["authority"],"intervention_point":false}]
}
```
- Stages: contact → deception → compliance → extraction
- English technique labels are `authority`, `urgency`, `fear`, `isolation`, `rapport_building`, `compliance_inducement` and `social_proof`.
- In simulated phishing dialogues, `fraud_type.primary_code` identifies one of 59 leaf classes.
  `primary_path` lists its ancestors and `leaf` gives its name. See the [taxonomy](../knowledge_base/taxonomy_t1_t9.json).
- `modus_operandi` (T6/T8) and `laundering_overlay` (T9) are auxiliary fields.
- FSS transcripts have speaker labels only. The values `null` (stage), `[]` (techniques) and `false` (intervention point) are placeholders.

The Korean files use Korean speaker and outcome labels, e.g. `사기범` and `성공`.

### negative (normal) — everyday-conversation (a) subset
```jsonc
{
  "id": "neg_unified_0329",
  "source": "synthetic",
  "label": "negative",
  "fraud_type": {
    "relationship_type": "coworker",     // occupies the position of positive's primary_code
    "primary_type": "sharing"
  },
  "modus_operandi": [], "laundering_overlay": [],
  "channel": "call",
  "outcome": "",                          // mostly an empty string in the release
  "susceptibility": null,
  "victim_persona": { /* Nemotron fields */ },
  "source_url": null,
  "turns": [{"idx":0,"speaker":"coworker","text":"...",
             "stage":"greeting","psych_technique":[],"intervention_point":false}],
  "split": "train"
}
```
- Field names are compatible with the positive schema, but `fraud_type` holds a
  `relationship type × purpose type` pair instead of a T-code (relationship types include
  child, son, younger sibling, friend, coworker, junior schoolmate, etc.).
- `outcome` and `susceptibility` are mostly empty in the final release (the design intent and
  the measured release differ — see `docs/METHODOLOGY.md` §4.2).
- In the consultation file, `label` gives the consultation topic. Both normal files are negative examples for Task 1.

## Supported Tasks
1. **Phishing detection** uses all four sources, including real FSS transcripts and both normal subsets.
2. **Fraud-type classification** predicts one primary leaf class.
3. **Stage and persuasion technique recognition** labels the latest utterance.
4. **Intervention timing** evaluates when to intervene.

Tasks 2–4 apply to correctly detected simulated phishing cases with the required annotations.
See the [evaluation protocol](../docs/METHODOLOGY.md#9-evaluation-protocol).

## Quality
- Simulated phishing — all 2,000 dialogues passed ten structural checks. An independent LLM reviewed 36 dialogues. Three annotators independently labeled 30 dialogues (532 utterances).
- (negative, everyday-conversation) Rule-based format/signal validation (up to 3 retries) +
  LLM-based QC across 3 axes (structural/rhythmic naturalness, referential consistency,
  content/strategy preservation)
- See [Quality Assurance and Metrics](../docs/METHODOLOGY.md#8-quality-assurance-and-metrics).

## Ethics
For detection and defense research only. The release contains FSS transcript text,
masked financial consultations and simulated dialogues. FSS recordings are excluded.

## Build
```bash
python build_benchmark.py   # synth_dialogues.json + fss_dialogues.json → MT-PhishingBench.json/.jsonl
# See docs/METHODOLOGY.md §7.2 for the negative(daily) subset's generation/verification/QC pipeline
```
