"""
Human check: pick a random sample of sentences for YOU to label by hand.

The AI's label is hidden in the file so it does not influence you.
Open results/review.csv in Excel, fill in the my_label column with
hawkish / neutral / dovish, save it, then run evaluate.py again.

Run:  python review.py          (30 sentences)
      python review.py --n 50
"""
import argparse
import os

import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--fake", action="store_true")
    args = ap.parse_args()
    suffix = "_fake" if args.fake else ""

    out = "results/review.csv"
    if os.path.exists(out):
        print(f"{out} already exists. Delete it first if you want a new sample.")
        return
    sent = pd.read_csv(f"data/sentences{suffix}.csv")
    sample = sent.sample(n=min(args.n, len(sent)), random_state=42)[["date", "sentence"]]
    sample["my_label"] = ""
    os.makedirs("results", exist_ok=True)
    sample.to_csv(out, index=False)
    print(f"Wrote {len(sample)} sentences to {out}. Fill in my_label, then run evaluate.py.")


if __name__ == "__main__":
    main()
