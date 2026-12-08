# RBA Policy Tone Tracker

**Live demo:** https://rba-tone-tracker-z7drt2rtfb4ms5nmevcnqu.streamlit.app/

**Use case brief:** [How this could be piloted in a team](USE_CASE_BRIEF.md)

How hawkish or dovish does the Reserve Bank of Australia sound, and does that tone help predict its next cash rate decision?

This project collects every RBA monetary policy decision statement since 2015, uses an LLM to label each sentence as **hawkish**, **neutral** or **dovish**, turns those labels into a tone index for each meeting, and checks whether the index helps predict the direction of the next cash rate decision. A Streamlit dashboard shows the tone index against the cash rate and lets you open any meeting to see the sentence-level labels behind its score.

## Why

Central bank language moves markets, and reading every statement by hand is slow. RBA staff have published research on measuring the hawkish/dovish tilt of RBA communication ("Ornithologist", arXiv:2505.09083) and found it carries information about the future cash rate path. This is a small, student-scale version of that idea, built to learn how an AI text pipeline can be made **checkable**, not just impressive.

## How it works

| Step | File | What it does |
|---|---|---|
| 1. Collect | `scrape.py` | Reads the RBA Cash Rate Target page (meeting dates, changes, links) and downloads each decision statement. Raw HTML is cached. |
| 2. Label | `label.py`, `tone.py` | Splits statements into sentences. One LLM call per statement labels every sentence by its number (temperature 0, JSON output). Code checks the output; anything missing or invalid becomes `unlabelled` instead of being guessed. A hand-written word list gives a simple baseline. |
| 3. Check by hand | `review.py` | Samples sentences for me to label myself (AI labels hidden) to measure how often the AI agrees with a person. |
| 4. Evaluate | `evaluate.py` | Uses the tone of meeting *t* to predict the direction of meeting *t+1* (up / hold / down), walk-forward so the model never sees the future. Compared against "always hold" and "repeat last move". |
| 5. Dashboard | `app.py` | Tone vs cash rate chart, per-meeting view showing each label beside its sentence, AI summary (clearly marked as AI-generated), evaluation results. |

**Tone index** = (hawkish sentences - dovish sentences) / labelled sentences. +1 is fully hawkish, -1 fully dovish.

## Results

Data: 123 RBA decision statements (Feb 2015 to Nov 2026), 4,021 sentences labelled by the LLM (2 left unlabelled after validation).

**Human check:** I hand labelled 30 randomly chosen sentences without seeing the AI's labels. The LLM agreed with me on 67% (20 of 30); the word list agreed on 40% (12 of 30). This is agreement with one person, not a definitive accuracy measure.

**Does tone predict the direction of the next decision?**
Walk-forward test, Jul 2020 to Sep 2026 (61 meetings: 39 holds, 18 rises, 4 cuts).

| Method | Accuracy | Correct |
|---|---|---|
| Always "hold" | 64% | 39 of 61 |
| Repeat last move | 72% | 44 of 61 |
| Logistic regression on LLM tone | 62% | 38 of 61 |
| Logistic regression on word-list tone | 64% | 39 of 61 |

**Correlation of tone with the next decision** (Spearman, all 122 meetings, separate from the predictive test)
- LLM tone: 0.51
- Word-list tone: 0.13

**What this means**
- The LLM labels agree with a person more often than the word list does (67% vs 40%), and its tone index has a stronger association with the next decision across all meetings (0.51 vs 0.13).
- But tone on its own did not beat simple rules at predicting the next move. "Repeat last move" was the best method (72%).
- A likely reason: the training period (2015 to mid 2020) contained no rate rises, so the model could not predict the 2022 hiking cycle until it had seen one. This is a regime change problem, not just a modelling one.
- The correlation is measured across all meetings, not only the test period, and part of it may reflect the fact that rate moves tend to follow each other.
- Two-thirds agreement is useful for spotting broad trends, but not reliable enough to trust sentence by sentence without review.

**Next steps:** combine tone with the previous move rather than using tone alone, label a larger review sample with a second person, and test on board minutes as well as statements.

## Limitations

- Small sample (about 120 meetings), and most decisions are holds, so accuracy numbers move a lot with a few meetings.
- The human check is 30 sentences labelled by one person.
- Tone is only one input. The RBA also weighs data releases and forecasts this project does not use.
- The word-list baseline is short and hand-written.
- Sentence splitting is rule-based and can split or merge sentences wrongly.
- The LLM can mislabel sentences, especially ones that mention both risks. Labels are not explained by the model.

## Risks and safeguards

- **Incorrect or misattributed output:** the model only returns a label for each numbered sentence, so it cannot rewrite the stored text, and invalid output is caught by code. This does not stop a wrong label or an inaccurate AI summary, which is why the human check matters.
- **Human review:** a hand-labelled random sample (30 sentences) measured how often the AI agrees with a person: 67%.
- **Transparency:** calculated figures (cash rate, changes, tone index) are shown separately from AI-generated summaries.
- **Data:** only public RBA publications are used. No personal data. The API key is never stored in the code or repo.
- **Not advice:** for learning and exploration only.

## Run it yourself

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scrape.py                   # about 2 to 3 minutes the first time
export OPENAI_API_KEY=sk-...       # Windows PowerShell: $env:OPENAI_API_KEY="sk-..."
python label.py --limit 3          # test on 3 statements first
python label.py                    # label everything (cheap with gpt-4o-mini)
python review.py                   # then fill in results/review.csv by hand
python evaluate.py
streamlit run app.py
```

No API key? `python label.py --fake` runs the whole pipeline with the word list instead of the LLM, so you can test everything offline.

## Data sources

- Reserve Bank of Australia, Cash Rate Target: https://www.rba.gov.au/statistics/cash-rate/
- Reserve Bank of Australia, monetary policy decision statements (media releases linked from the page above)
- Collection date is recorded in `data/SOURCES.md`.

## Built with

Python, pandas, BeautifulSoup, scikit-learn, OpenAI API (gpt-4o-mini), Streamlit, Altair. Built with Claude as an AI coding assistant. I ran, checked and evaluated each step and interpreted the results.
