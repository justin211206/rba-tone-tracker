"""
Shared helpers: sentence splitting, a simple word-list baseline,
and the LLM labeller.
"""
import json
import os
import re

LABELS = ["hawkish", "neutral", "dovish"]

# ---------------------------------------------------------------------------
# Sentence splitting
# ---------------------------------------------------------------------------
_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\"'])")


def split_sentences(text: str) -> list[str]:
    """Split statement text into sentences (one paragraph per line in the input)."""
    out = []
    for para in str(text).split("\n"):
        for s in _SPLIT.split(para.strip()):
            s = s.strip()
            if len(s) > 15:  # drop fragments like headings or "Enquiries"
                out.append(s)
    return out


# ---------------------------------------------------------------------------
# Baseline: a small hand-written word list. Deliberately simple, so the LLM
# has something honest to be compared against.
# ---------------------------------------------------------------------------
HAWKISH_TERMS = [
    "inflation remains", "inflation is too high", "elevated", "upside risk", "upside risks",
    "increase the cash rate", "raise", "tighten", "tightening", "further increases",
    "strong demand", "labour market remains tight", "persistent", "above target",
    "not yet", "vigilant", "capacity pressures", "wage pressures",
]
DOVISH_TERMS = [
    "lower the cash rate", "reduce the cash rate", "easing", "ease", "cut",
    "downside risk", "downside risks", "subdued", "weak", "weaker", "spare capacity",
    "below target", "slowing", "unemployment has risen", "accommodative", "support the economy",
    "moderated", "declined", "softer",
]


def dictionary_label(sentence: str) -> str:
    s = sentence.lower()
    h = sum(s.count(t) for t in HAWKISH_TERMS)
    d = sum(s.count(t) for t in DOVISH_TERMS)
    if h > d:
        return "hawkish"
    if d > h:
        return "dovish"
    return "neutral"


# ---------------------------------------------------------------------------
# LLM labeller
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You classify sentences from Reserve Bank of Australia monetary policy statements.

For each numbered sentence, label its monetary policy tone:
- hawkish: points toward higher interest rates or tighter policy (e.g. inflation too high or persistent, upside risks to inflation, tight labour market, need to raise rates or stay restrictive).
- dovish: points toward lower interest rates or easier policy (e.g. inflation falling toward target, weak growth, rising unemployment, downside risks, scope to cut).
- neutral: factual description or balanced statements with no clear policy direction.

Rules:
- Judge each sentence on its own words. Do not use outside knowledge of what the RBA did later.
- Return one entry per sentence, using the sentence's number. Do not rewrite or quote sentences.
- confidence is a number from 0 to 1.
- summary: two plain-English sentences summarising the statement, using only what it says.

Return JSON only:
{"labels": [{"i": 1, "label": "hawkish", "confidence": 0.8}, ...], "summary": "..."}"""


def llm_label(sentences: list[str], model: str | None = None) -> dict:
    """Label a whole statement in one API call. Returns {"labels": [...], "summary": str}."""
    from openai import OpenAI  # imported here so --fake runs without an API key

    client = OpenAI()  # reads OPENAI_API_KEY from the environment
    model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    numbered = "\n".join(f"{i}. {s}" for i, s in enumerate(sentences, 1))
    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": numbered},
        ],
    )
    data = json.loads(resp.choices[0].message.content)
    return validate(data, len(sentences))


def validate(data: dict, n: int) -> dict:
    """Make sure every sentence got exactly one valid label. Missing ones become 'unlabelled'."""
    by_i = {}
    for item in data.get("labels", []):
        try:
            i = int(item["i"])
        except (KeyError, TypeError, ValueError):
            continue
        label = str(item.get("label", "")).lower().strip()
        if 1 <= i <= n and label in LABELS:
            conf = item.get("confidence")
            try:
                conf = max(0.0, min(1.0, float(conf)))
            except (TypeError, ValueError):
                conf = None
            by_i[i] = {"i": i, "label": label, "confidence": conf}
    labels = [by_i.get(i, {"i": i, "label": "unlabelled", "confidence": None}) for i in range(1, n + 1)]
    return {"labels": labels, "summary": str(data.get("summary", "")).strip()}


def fake_label(sentences: list[str]) -> dict:
    """Offline stand-in for the LLM (uses the word list). For testing the pipeline only."""
    return {
        "labels": [{"i": i, "label": dictionary_label(s), "confidence": None} for i, s in enumerate(sentences, 1)],
        "summary": "[offline test mode: no AI summary]",
    }


def tone_index(labels: list[str]) -> float:
    """(hawkish - dovish) / number of labelled sentences. Range -1 (all dovish) to +1 (all hawkish)."""
    used = [l for l in labels if l in LABELS]
    if not used:
        return float("nan")
    return (used.count("hawkish") - used.count("dovish")) / len(used)
