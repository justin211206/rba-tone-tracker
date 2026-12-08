# Evaluation results

Meetings with a next decision: 122 (2015-02-04 to 2026-09-30)
Test period: 2020-07-08 to 2026-09-30 (61 meetings)
Next decisions in test period: {'hold': 39, 'up': 18, 'down': 4}

## Predicting the direction of the next decision

| Method | Accuracy | Correct |
|---|---|---|
| Always "hold" | 64% | 39 of 61 |
| Repeat last move | 72% | 44 of 61 |
| Logistic regression on LLM tone | 62% | 38 of 61 |
| Logistic regression on word-list tone | 64% | 39 of 61 |

## Correlation of tone with the next decision (Spearman, all meetings)

- LLM tone: 0.51
- Word-list tone: 0.13

## Agreement with my own labels (30 sentences I labelled by hand)

- LLM agrees with me: 67%
- Word list agrees with me: 40%

## How to read this

- Most meetings are holds, so 'Always hold' is a strong baseline. A method is only useful if it beats it.
- The sample is small, so a few meetings change the accuracy a lot. Treat these as indicative, not proof.
- The walk-forward model can only predict a move type (e.g. 'up') after it has seen one in training.
