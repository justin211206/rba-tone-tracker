"""
Step 4: the dashboard.

Run:  streamlit run app.py
"""
import os

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="RBA Policy Tone Tracker", layout="wide")

REAL = os.path.exists("data/meeting_tone.csv")
SUFFIX = "" if REAL else "_fake"


@st.cache_data
def load():
    tone = pd.read_csv(f"data/meeting_tone{SUFFIX}.csv", parse_dates=["date"]).sort_values("date")
    sent = pd.read_csv(f"data/sentences{SUFFIX}.csv", parse_dates=["date"])
    return tone, sent


tone, sent = load()

st.title("RBA Policy Tone Tracker")
st.caption(
    "How hawkish or dovish does the Reserve Bank of Australia sound, and does that tone "
    "help predict its next cash rate decision? Built from public RBA statements."
)
if not REAL:
    st.warning("Showing OFFLINE TEST data (word-list labels, no AI). Run label.py to use real AI labels.")

# ---------------------------------------------------------------- chart
st.subheader("Tone index vs cash rate")
use = st.radio(
    "Tone measure", ["LLM labels", "Word-list baseline"], horizontal=True,
    help="Tone index = (hawkish sentences - dovish sentences) / labelled sentences. +1 = all hawkish, -1 = all dovish.",
)
col = "tone_llm" if use == "LLM labels" else "tone_wordlist"

base = alt.Chart(tone).encode(x=alt.X("date:T", title=None))
tone_line = base.mark_line(point=True, color="#c0392b").encode(
    y=alt.Y(f"{col}:Q", title="Tone index (+ hawkish, - dovish)", scale=alt.Scale(domain=[-1, 1])),
    tooltip=[alt.Tooltip("date:T"), alt.Tooltip(f"{col}:Q", format=".2f", title="tone"),
             alt.Tooltip("cash_rate:Q", title="cash rate %"), alt.Tooltip("change_bps:Q", title="change (bps)")],
)
rate_line = base.mark_line(interpolate="step-after", color="#2c3e50").encode(
    y=alt.Y("cash_rate:Q", title="Cash rate target (%)")
)
st.altair_chart(alt.layer(tone_line, rate_line).resolve_scale(y="independent").properties(height=380),
                width="stretch")
st.caption("Red: tone of each decision statement. Dark line: cash rate target. Source: rba.gov.au")

# ---------------------------------------------------------------- meeting drill-down
st.subheader("Look inside a meeting")
dates = tone["date"].dt.date.tolist()[::-1]
pick = st.selectbox("Meeting", dates, format_func=lambda d: d.strftime("%d %b %Y"))
m = tone[tone["date"].dt.date == pick].iloc[0]

c1, c2, c3 = st.columns(3)
c1.metric("Cash rate after meeting", f"{m['cash_rate']:.2f}%", f"{int(m['change_bps']):+d} bps" if pd.notna(m["change_bps"]) else None)
c2.metric("LLM tone index", f"{m['tone_llm']:+.2f}")
c3.metric("Word-list tone index", f"{m['tone_wordlist']:+.2f}")
st.markdown(
    f"**Figures above are calculated from RBA data.** [Read the statement]({m['url']})"
    + (f" · [Minutes]({m['minutes_url']})" if isinstance(m.get("minutes_url"), str) else "")
)
st.info(f"**AI summary (generated, check against the statement):** {m['summary']}")

s = sent[sent["date"].dt.date == pick][["sentence", "llm_label", "confidence", "wordlist_label"]]
colours = {"hawkish": "#fadbd8", "dovish": "#d6eaf8", "neutral": "", "unlabelled": "#fcf3cf"}
st.dataframe(
    s.style.map(lambda v: f"background-color: {colours.get(v, '')}", subset=["llm_label", "wordlist_label"]),
    width="stretch", hide_index=True,
)
st.caption("Each label points to the original sentence, so every score can be checked by a person.")

# ---------------------------------------------------------------- results
eval_path = f"results/eval{SUFFIX}.md"
if os.path.exists(eval_path):
    with st.expander("Evaluation: does tone predict the next decision?"):
        st.markdown(open(eval_path, encoding="utf-8").read())

with st.expander("Method, limitations and risks"):
    st.markdown(
        """
- **Method:** each statement is split into sentences. An LLM labels each one hawkish, neutral or dovish
  (one API call per statement, temperature 0, JSON output checked by code). A simple word list gives a baseline to compare against.
- **Human review:** I hand-labelled a random sample of 30 sentences without seeing the AI's labels. The LLM agreed with me on 67% (20 of 30), against 40% for the word list. This is agreement with one person, not a definitive accuracy measure.
- **Limitations:** small sample of meetings; tone is only one input to RBA decisions; the word list is hand-written and basic;
  sentence splitting is rule-based and can make mistakes.
- **Risks:** LLM labels can be wrong or inconsistent, so outputs are for exploration only, not advice.
  Summaries are AI-generated and may omit detail. Only public data is used; no personal data is processed.
- **Related work:** RBA staff have published research on measuring the hawkish/dovish tone of RBA communication
  ("Ornithologist", arXiv:2505.09083). This project is a small student-scale version of that idea.
"""
    )
