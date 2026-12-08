"""
Step 2: label every sentence and build a tone index per meeting.

Each statement is sent to the LLM once (one API call per statement). Results
are cached in data/labels/, so re-running only labels new statements.

Outputs
  data/sentences.csv     one row per sentence: date, sentence, LLM label, confidence, word-list label
  data/meeting_tone.csv  one row per meeting: tone indexes, summary, cash rate data

Run:  python label.py --limit 3   (test on 3 statements first, about 1 cent)
      python label.py             (everything)
      python label.py --fake      (no API key needed; uses the word list instead of the LLM)
"""
import argparse
import json
import os

import pandas as pd

from tone import dictionary_label, fake_label, llm_label, split_sentences, tone_index

LABEL_DIR = os.path.join("data", "labels")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="only label the N most recent statements")
    ap.add_argument("--fake", action="store_true", help="offline test mode, no API calls")
    args = ap.parse_args()

    label_dir = LABEL_DIR + ("_fake" if args.fake else "")
    os.makedirs(label_dir, exist_ok=True)
    statements = pd.read_csv("data/statements.csv", parse_dates=["date"]).sort_values("date")
    if args.limit:
        statements = statements.tail(args.limit)

    sentence_rows, meeting_rows = [], []
    for row in statements.itertuples():
        sentences = split_sentences(row.text)
        cache = os.path.join(label_dir, f"{row.date.date()}.json")
        if os.path.exists(cache):
            with open(cache, encoding="utf-8") as f:
                result = json.load(f)
        else:
            result = fake_label(sentences) if args.fake else llm_label(sentences)
            result["sentences"] = sentences
            with open(cache, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=1)
            print(f"labelled {row.date.date()} ({len(sentences)} sentences)")

        sentences = result["sentences"]
        llm_labels = [x["label"] for x in result["labels"]]
        dict_labels = [dictionary_label(s) for s in sentences]
        for s, lab, d in zip(sentences, result["labels"], dict_labels):
            sentence_rows.append(
                {"date": row.date.date(), "sentence": s, "llm_label": lab["label"],
                 "confidence": lab["confidence"], "wordlist_label": d, "url": row.url}
            )
        meeting_rows.append(
            {
                "date": row.date.date(),
                "tone_llm": tone_index(llm_labels),
                "tone_wordlist": tone_index(dict_labels),
                "n_sentences": len(sentences),
                "n_unlabelled": llm_labels.count("unlabelled"),
                "summary": result.get("summary", ""),
                "url": row.url,
            }
        )

    sent = pd.DataFrame(sentence_rows)
    tone = pd.DataFrame(meeting_rows)
    meetings = pd.read_csv("data/meetings.csv", parse_dates=["date"])
    meetings["date"] = meetings["date"].dt.date
    tone = tone.merge(meetings[["date", "change_bps", "cash_rate", "minutes_url"]], on="date", how="left")

    suffix = "_fake" if args.fake else ""
    sent.to_csv(f"data/sentences{suffix}.csv", index=False)
    tone.to_csv(f"data/meeting_tone{suffix}.csv", index=False)
    agree = (sent["llm_label"] == sent["wordlist_label"]).mean()
    print(f"\n{len(tone)} meetings, {len(sent)} sentences.")
    print(f"LLM and word list agree on {agree:.0%} of sentences.")
    print(f"Unlabelled sentences: {(sent['llm_label'] == 'unlabelled').sum()}")


if __name__ == "__main__":
    main()
