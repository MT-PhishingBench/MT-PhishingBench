## Evaluation on the Original Korean Corpus

To verify whether our empirical findings generalize across languages, we evaluated the same eight LLMs on the original Korean version of the held-out test split (1,040 conversations; 22,901 checkpoints) using the identical stateless online-prefix protocol and evaluation metrics as in the main paper.

### Overall Performance (Korean)

| Model Type | LLM | Task 1 ($F_2$) | Task 2 (Hier. $F$) | Task 3 (Ex. $F_1$) | Task 4 (Timing) | Composite |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Commercial** | **GPT-5** | **0.973 ± 0.006** (1st) | **0.631 ± 0.021** (2nd) | **0.425 ± 0.019** (2nd) | **0.951 ± 0.008** (1st) | **0.745 ± 0.014** (2nd) |
| | **Gemini-Pro** | **0.914 ± 0.013** (3rd) | **0.589 ± 0.022** (3rd) | **0.376 ± 0.029** (3rd) | **0.897 ± 0.011** (3rd) | **0.694 ± 0.019** (3rd) |
| | **Claude-4 Sonnet** | **0.959 ± 0.010** (2nd) | **0.774 ± 0.015** (1st) | **0.438 ± 0.022** (1st) | **0.916 ± 0.005** (2nd) | **0.772 ± 0.013** (1st) |
| | **GPT-3.5** | 0.812 ± 0.020 | 0.433 ± 0.028 | 0.309 ± 0.033 | 0.882 ± 0.014 | 0.609 ± 0.024 |
| **Open-weight** | **Qwen3-32B** | 0.861 ± 0.022 | 0.341 ± 0.041 | 0.298 ± 0.031 | 0.878 ± 0.021 | 0.595 ± 0.029 |
| | **DeepSeek-R1-32B** | 0.798 ± 0.028 | 0.293 ± 0.045 | 0.338 ± 0.032 | 0.854 ± 0.026 | 0.571 ± 0.033 |
| | **Gemma3-27B** | 0.733 ± 0.039 | 0.204 ± 0.042 | 0.264 ± 0.040 | 0.810 ± 0.025 | 0.503 ± 0.037 |
| | **Llama3.1-8B** | 0.471 ± 0.047 | 0.108 ± 0.048 | 0.219 ± 0.045 | 0.355 ± 0.032 | 0.288 ± 0.043 |


*Note: ± denotes the standard deviation over 150 bootstrap resamples. Composite is the unweighted mean of the four task metrics. Bold marks the top three models per column, with ranks in parentheses.*


Overall, the Korean evaluation closely mirrors the trends observed on the English test split in Table 2 of the main paper. Model rankings remain consistent across every task and the composite metric, with GPT-5 leading on phishing detection (Task 1) and intervention timing (Task 4), and Claude-4 Sonnet achieving the highest scores on fraud-type classification (Task 2), social-engineering dynamics (Task 3), and overall composite performance. Likewise, the pronounced gap between strong detection/timing performance and weaker fine-grained fraud understanding (Tasks 2 and 3) persists across the commercial models, while `Qwen3-32B` and `DeepSeek-R1-32B` exhibit modest gains on the original Korean dialogues compared to their English results.