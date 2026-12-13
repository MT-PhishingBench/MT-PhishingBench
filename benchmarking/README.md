# MT-PhishingBench scoring

Run the scorer from the repository root with Python 3.

```sh
python3 benchmarking/pipeline/G_eval/script/g1_score.py \
  --responses responses.jsonl \
  --answers a4_answer.jsonl \
  --out_detail case_scores.jsonl \
  --out_report score_report.md
```

`responses.jsonl` contains one parsed model response per turn. Start `checkpoint_idx` at zero for each conversation.

```json
{"case_id":"example","checkpoint_idx":0,"parsed":{"task1_detection":{"is_phishing":true},"task2_fraud_type":{"code":"T1.1.1"},"task3_current_turn":{"stage":"contact","psych_technique":["권위"]},"task4_intervention":{"intervene_now":true}}}
```

`a4_answer.jsonl` contains one answer per `case_id`. Turn labels and intervention points use the same zero-based indices. For persuasion techniques, use the Korean `name` values from the [technique vocabulary](../knowledge_base/persuasion_techniques.json) in both files.

Each labeled turn requires a `speaker_role`: `"attacker"` (dataset speaker `사기범` / `Fraudster`) or `"victim"` (`피해자` / `Victim`). Persuasion-technique scores are averaged over attacker turns only, because victim turns carry no technique labels. Stage accuracy uses all labeled turns.

```json
{"case_id":"example","label":"phishing","fraud_type":{"primary_code":"T1.1.1"},"task2_ood":false,"turn_labels":[{"idx":0,"speaker_role":"attacker","stage":"contact","psych_technique":["권위"]}],"has_intervention_deadline":true,"intervention_point_idx":0}
```

The scorer writes per-conversation scores to `case_scores.jsonl` and aggregate metrics to `score_report.md`.
