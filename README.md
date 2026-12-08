# RBA Policy Tone Tracker

**Live demo:** _add your Streamlit link here_

How hawkish or dovish does the Reserve Bank of Australia sound, and does that tone help predict its next cash rate decision?

This project collects every RBA monetary policy decision statement since 2015, uses an LLM to label each sentence as **hawkish**, **neutral** or **dovish**, turns those labels into a tone index for each meeting, and checks whether the index helps predict the direction of the next cash rate decision. A Streamlit dashboard shows the tone index against the cash rate and lets you open any meeting to see the sentence-level labels behind its score.

_Screenshot: add one here after deploying._

## Why

Central bank language moves markets, and reading every statement by hand is slow. RBA staff have published research on measuring the hawkish/dovish tilt of RBA communication ("Ornithologist", arXiv:2505.09083) and found it carries information about the future cash rate path. This is a small, student-scale version of that idea, built to learn how an AI text pipeline can be made **checkable**, not just impressive.

## How it works

| Step | File | What it does |
|---|---|---|
| 1. Collect | `scrape.py` | Reads the RBA Cash Rate Target page (meeting dates, changes, links) and downloads each decision statement. Raw HTML is cached. |
| 2. Label | `label.py`, `tone.py` | Splits statements into sentences. One LLM call per statement labels every sentence by its number (temperature 0, JSON output). Code checks the output; anything missing or invalid becomes `unlabelled` instead of being guessed. A hand-written word list gives a simple baseline. |
| 3. Check by hand | `review.py` | Samples sentences for me to label myself (AI labels hidden) so I can measure how often the AI agrees with a person. |
| 4. Evaluate | `evaluate.py` | Uses the tone of meeting *t* to predict the direction of meeting *t+1* (up / hold / down), walk-forward so the model never sees the future. Compared against "always hold" and "repeat last move". |
| 5. Dashboard | `app.py` | Tone vs cash rate chart, per-meeting drill-down with the original sentences, AI summary (clearly marked as AI-generated), evaluation results. |

**Tone index** = (hawkish sentences - dovish sentences) / labelled sentences. +1 is fully hawkish, -1 fully dovish.

## Results

_Copy the tables from `results/eval.md` here after running. Do not edit the numbers by hand._

## Limitations

- Small sample (about 120 meetings), and most decisions are holds, so accuracy numbers move a lot with a few meetings.
- Tone is only one input. The RBA also weighs data releases and forecasts this project does not use.
- The word-list baseline is short and hand-written.
- Sentence splitting is rule-based and can split or merge sentences wrongly.
- The LLM can mislabel sentences, especially ones that mention both risks. Labels are not explained by the model.

## Risks and safeguards

- **Hallucination:** the model only returns a label and a number for each sentence. It never rewrites the text, so every score links back to the RBA's original words. Invalid output is caught by code.
- **Human review:** a hand-labelled sample measures how far the AI can be trusted.
- **Transparency:** calculated figures (cash rate, changes, tone index) are shown separately from AI-generated summaries.
- **Data:** only public RBA publications are used. No personal data.
- **Not advice:** for learning and exploration only.

## Run it yourself

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scrape.py                   # about 2 to 3 minutes the first time
export OPENAI_API_KEY=sk-...       # Windows: set OPENAI_API_KEY=sk-...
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

Python, pandas, BeautifulSoup, scikit-learn, OpenAI API, Streamlit, Altair. Developed with help from AI coding assistants; all design choices, checks and results are my own.
