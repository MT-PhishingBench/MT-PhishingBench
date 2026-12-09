# Evaluation Prompts (Expert-Guided Prompting)

These four files contain the expert guidance appended to the common task instructions
in RQ2. The zero-shot baseline uses the common instructions alone.

## Condition Mapping

| File | Paper condition | Perspective | Target task |
|---|---|---|---|
| *(no file, zero-shot)* | Baseline | No expert context appended | All |
| `1. Financial Fraud (Fraud-type expert).txt` | Financial Fraud | Financial-crime investigator | Task 2 (fraud-type classification) |
| `2. Social Engineering (Social-engineering expert).txt` | Social Engineering | Crime-script (Cornish 1994) / persuasion analyst | Task 3 (stage & persuasion technique) |
| `3. Intervention (Intervention expert).txt` | Intervention | Financial consumer-protection specialist | Task 4 (intervention timing) |
| `4. Integrated (Integrated expert).txt` | Integrated Expert | Combines the three perspectives above into one prompt | Tasks 2, 3, 4 |

All five conditions share the same output schema and scoring rules. Each judgment uses only
the dialogue observed through the current turn.

In RQ2, the integrated prompt did not consistently outperform the individual expert prompts.
