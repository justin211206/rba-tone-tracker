"""
Step 3: does the tone of today's statement help predict the NEXT decision?

For each meeting t we use the tone of statement t and try to predict the
direction of the cash rate change at meeting t+1 (up / hold / down).

Compared methods
  1. Always "hold"              (naive baseline: most meetings are holds)
  2. Repeat last move           (next move = direction of this meeting's move)
  3. Logistic regression on LLM tone
  4. Logistic regression on word-list tone

Evaluation is walk-forward: to predict meeting t+1 the model is trained only
on meetings before it, so it never sees the future.

Also: if you have filled in results/review.csv (see review.py), this checks
how often the LLM and the word list agree with your own labels.

Output: results/eval.md  (all numbers are computed here; nothing is typed in by hand)

Run:  python evaluate.py            (uses data/meeting_tone.csv)
      python evaluate.py --fake     (uses the offline test files)
"""
import argparse
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

DIRS = {-1: "down", 0: "hold", 1: "up"}


def walk_forward(x: np.ndarray, y: np.ndarray, start: int) -> np.ndarray:
    preds = []
    for k in range(start, len(y)):
        xs, ys = x[:k].reshape(-1, 1), y[:k]
        if len(set(ys)) < 2:
            preds.append(pd.Series(ys).mode()[0])
            continue
        m = LogisticRegression(max_iter=1000).fit(xs, ys)
        preds.append(m.predict(x[k : k + 1].reshape(-1, 1))[0])
    return np.array(preds)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--train-frac", type=float, default=0.5, help="share of meetings used before testing starts")
    args = ap.parse_args()
    suffix = "_fake" if args.fake else ""

    df = pd.read_csv(f"data/meeting_tone{suffix}.csv", parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    df["dir"] = np.sign(df["change_bps"].fillna(0)).astype(int)
    df["next_dir"] = df["dir"].shift(-1)
    data = df.dropna(subset=["next_dir", "tone_llm", "tone_wordlist"]).copy()
    data["next_dir"] = data["next_dir"].astype(int)

    y = data["next_dir"].to_numpy()
    start = max(10, int(len(data) * args.train_frac))
    y_test = y[start:]
    test_dates = data["date"].iloc[start:]

    results = {
        'Always "hold"': np.zeros_like(y_test),
        "Repeat last move": data["dir"].to_numpy()[start:],
        "Logistic regression on LLM tone": walk_forward(data["tone_llm"].to_numpy(), y, start),
        "Logistic regression on word-list tone": walk_forward(data["tone_wordlist"].to_numpy(), y, start),
    }

    corr_llm = data["tone_llm"].corr(data["next_dir"], method="spearman")
    corr_wl = data["tone_wordlist"].corr(data["next_dir"], method="spearman")
    counts = pd.Series(y_test).map(DIRS).value_counts().to_dict()

    lines = [
        "# Evaluation results" + (" (OFFLINE TEST MODE, not real AI labels)" if args.fake else ""),
        "",
        f"Meetings with a next decision: {len(data)} ({data['date'].min().date()} to {data['date'].max().date()})",
        f"Test period: {test_dates.min().date()} to {test_dates.max().date()} ({len(y_test)} meetings)",
        f"Next decisions in test period: {counts}",
        "",
        "## Predicting the direction of the next decision",
        "",
        "| Method | Accuracy | Correct |",
        "|---|---|---|",
    ]
    for name, p in results.items():
        acc = (p == y_test).mean()
        lines.append(f"| {name} | {acc:.0%} | {(p == y_test).sum()} of {len(y_test)} |")

    lines += [
        "",
        "## Correlation of tone with the next decision (Spearman, all meetings)",
        "",
        f"- LLM tone: {corr_llm:.2f}",
        f"- Word-list tone: {corr_wl:.2f}",
    ]

    review_path = "results/review.csv"
    if os.path.exists(review_path):
        rv = pd.read_csv(review_path)
        rv = rv[rv["my_label"].astype(str).str.lower().isin(["hawkish", "neutral", "dovish"])]
        if len(rv):
            sent = pd.read_csv(f"data/sentences{suffix}.csv")
            rv = rv.merge(sent[["sentence", "llm_label", "wordlist_label"]].drop_duplicates("sentence"), on="sentence", how="left")
            me = rv["my_label"].str.lower()
            lines += [
                "",
                f"## Agreement with my own labels ({len(rv)} sentences I labelled by hand)",
                "",
                f"- LLM agrees with me: {(rv['llm_label'] == me).mean():.0%}",
                f"- Word list agrees with me: {(rv['wordlist_label'] == me).mean():.0%}",
            ]

    lines += [
        "",
        "## How to read this",
        "",
        "- Most meetings are holds, so 'Always hold' is a strong baseline. A method is only useful if it beats it.",
        "- The sample is small, so a few meetings change the accuracy a lot. Treat these as indicative, not proof.",
        "- The walk-forward model can only predict a move type (e.g. 'up') after it has seen one in training.",
    ]

    os.makedirs("results", exist_ok=True)
    out = f"results/eval{suffix}.md"
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
