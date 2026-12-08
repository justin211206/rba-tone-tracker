# AI Use Case Brief: AI-Assisted Text Tagging with Human Review

*Author: Justin Yi. A student proposal based on my RBA Policy Tone Tracker project. Not an RBA document.*

## The problem

Analysts often need to read large sets of text, such as policy statements, minutes, public submissions or liaison notes, and tag what each part says. Doing this by hand is slow and hard to repeat consistently. Using AI without checks is risky, because a wrong tag can quietly flow into analysis.

## The proposed use

Use an approved LLM to tag each sentence or paragraph against a fixed set of categories, then have a person review a sample before the results are relied on.

My tone tracker is a working prototype of this pattern:
- 123 RBA decision statements, 4,021 sentences tagged as hawkish, neutral or dovish
- the model only returns a tag for each numbered sentence, so it cannot rewrite the source text
- code rejects missing or invalid output instead of guessing
- a dashboard shows each tag beside its original sentence, so anyone can check it

## Who would use it

An analyst or team that regularly reviews a large body of text, for example to track how themes or tone change over time, or to triage public submissions before reading them in full.

## How to measure whether it helps

| Measure | How | What my prototype showed |
|---|---|---|
| Agreement with a person | Hand-label a random sample without seeing AI tags | 20 of 30 sentences (67%), vs 12 of 30 (40%) for a simple word list. An initial check, not a reliable estimate across all statements |
| Association | Does the tagged output move with the outcome of interest? | Across all meetings, tone had a 0.51 rank correlation with the next rate decision. This is an association, not a test of prediction |
| Predictive value | Does it beat a simple rule on unseen meetings? | No. In the same walk-forward test (61 meetings), tone alone scored 62% vs 72% for "repeat last move" |
| Time saved | Minutes per document, manual vs assisted | Not yet measured; would be the first pilot metric |
| Correction rate | Share of AI tags a reviewer changes | Not yet measured |

**Lesson:** on the 30 sentences reviewed, the LLM agreed with my labels more often than the word list did, but not often enough to trust sentence by sentence, and its tone did not beat a simple rule at predicting decisions. That is exactly why a human review step and a simple baseline belong in any rollout.

## Risks and controls

| Risk | Control |
|---|---|
| Wrong or inconsistent tags | Review a random sample and report the agreement rate; compare against a simple baseline; review all tags that would inform a consequential conclusion, and investigate uncertain or disputed cases |
| Incorrect or misattributed output | Model returns tags only, so it cannot rewrite the stored source text, and every tag is shown beside its sentence. This does not stop a wrong tag or an inaccurate AI summary, so those still need review |
| Over-reliance on a convincing output | Show tags beside the source; label AI summaries clearly as AI-generated |
| Sensitive or personal data (e.g. submissions) | Use only approved tools; do not send personal data to external models without approval |
| Tool not tracked | Record internally built AI tools in the organisation's AI register |

## How I would pilot it

1. Pick one team and one text set for two to four weeks.
2. Measure baseline time per document by hand.
3. Run the tool, review a random sample, and track agreement and correction rate.
4. Ask users whether the output changed or sped up their work.
5. Continue only if it saves meaningful time **and** agreement stays above a level the team agrees on in advance.

## What I learned

The most useful part of the project was not the AI tagging itself. It was measuring how far it could be trusted, and finding that a simple rule still beat it for prediction. I would bring the same approach to any AI use case: start small, measure against a baseline, keep a person in the loop, and be honest about the result.
