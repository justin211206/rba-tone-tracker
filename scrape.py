"""
Step 1: collect the data.

1. Reads the RBA "Cash Rate Target" page, which lists every Monetary Policy
   Board meeting with its date, the change in the cash rate, the new cash
   rate, and links to that meeting's statement and minutes.
2. Downloads the decision statement for every meeting from START_YEAR onward.

Outputs
  data/meetings.csv    one row per meeting (date, change, rate, links)
  data/statements.csv  one row per meeting (date, url, title, text)
  data/raw/            cached HTML, so re-running does not hit the RBA again

Run:  python scrape.py            (all meetings from 2015)
      python scrape.py --start 2023
"""
import argparse
import os
import time
from datetime import datetime, timezone

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE = "https://www.rba.gov.au"
CASH_RATE_PAGE = BASE + "/statistics/cash-rate/"
HEADERS = {"User-Agent": "Student research project (UNSW) - RBA tone tracker"}
RAW_DIR = os.path.join("data", "raw")


def get_html(url: str, cache_name: str) -> str:
    """Download a page once and cache it on disk."""
    os.makedirs(RAW_DIR, exist_ok=True)
    path = os.path.join(RAW_DIR, cache_name)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    with open(path, "w", encoding="utf-8") as f:
        f.write(resp.text)
    time.sleep(1)  # be polite to the RBA server
    return resp.text


def parse_meetings(html: str) -> pd.DataFrame:
    """Turn the cash rate table into a DataFrame."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")
    rows = []
    for tr in table.select("tbody tr"):
        th = tr.find("th")
        tds = tr.find_all("td")
        if th is None or len(tds) < 2:
            continue
        links = {a.get_text(strip=True): a.get("href") for a in tr.find_all("a")}
        rows.append(
            {
                "date": th.get_text(strip=True),
                "change_pct": tds[0].get_text(strip=True),
                "cash_rate": tds[1].get_text(strip=True),
                "statement_url": links.get("Statement"),
                "minutes_url": links.get("Minutes"),
            }
        )
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"], format="%d %b %Y")
    # Early rows can contain ranges like "17.00 to 17.50"; keep the last number.
    for col in ["change_pct", "cash_rate"]:
        df[col] = pd.to_numeric(
            df[col].str.replace("+", "", regex=False).str.split().str[-1],
            errors="coerce",
        )
    df["change_bps"] = (df["change_pct"] * 100).round().astype("Int64")
    for col in ["statement_url", "minutes_url"]:
        df[col] = df[col].apply(lambda u: BASE + u if isinstance(u, str) and u.startswith("/") else u)
    return df.sort_values("date").reset_index(drop=True)


def parse_statement(html: str) -> tuple[str, str]:
    """Return (title, body text) of a decision statement page."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.find("h1").get_text(" ", strip=True) if soup.find("h1") else ""
    body = soup.select_one(".rss-mr-content") or soup.select_one("#content")
    parts = []
    for el in body.find_all(["p", "li"]):
        # skip <p> inside <li> (would be counted twice)
        if el.name == "p" and el.find_parent("li") is not None:
            continue
        text = " ".join(el.get_text(" ", strip=True).split())
        if text:
            parts.append(text)
    return title, "\n".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=2015, help="first year to collect")
    args = ap.parse_args()
    os.makedirs("data", exist_ok=True)

    meetings = parse_meetings(get_html(CASH_RATE_PAGE, "cash_rate.html"))
    meetings.to_csv("data/meetings.csv", index=False)
    print(f"Saved {len(meetings)} meetings to data/meetings.csv")

    todo = meetings[(meetings["date"].dt.year >= args.start) & meetings["statement_url"].notna()]
    records = []
    for i, row in enumerate(todo.itertuples(), 1):
        cache = row.statement_url.rstrip("/").split("/")[-2] + "_" + row.statement_url.split("/")[-1]
        try:
            title, text = parse_statement(get_html(row.statement_url, cache))
        except Exception as e:  # one bad page should not stop the run
            print(f"  ! failed {row.statement_url}: {e}")
            continue
        records.append({"date": row.date.date(), "url": row.statement_url, "title": title, "text": text})
        print(f"[{i}/{len(todo)}] {row.date.date()}  {len(text):>5} chars")

    st = pd.DataFrame(records)
    st.to_csv("data/statements.csv", index=False)
    empty = (st["text"].str.len() < 200).sum()
    print(f"Saved {len(st)} statements to data/statements.csv ({empty} look too short, check them)")

    with open("data/SOURCES.md", "w", encoding="utf-8") as f:
        f.write(
            "# Data sources\n\n"
            f"Collected: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n\n"
            f"- Cash rate target and meeting list: {CASH_RATE_PAGE}\n"
            "- Decision statements: RBA media releases linked from that page\n"
            "- All data is public and published by the Reserve Bank of Australia.\n"
        )


if __name__ == "__main__":
    main()
