import re
from pathlib import Path

DICT_PATH = Path(__file__).resolve().parents[2] / "data" / "data_dictionary.md"

STOPWORDS = {
    "the", "and", "for", "what", "was", "our", "last", "how", "many",
    "much", "are", "is", "of", "in", "by", "per", "total", "show", "give",
}

DATE_WORDS = {
    "month", "months", "quarter", "quarters", "year", "years", "week",
    "weeks", "day", "days", "yesterday", "today", "last", "date", "period",
}


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", text.lower())
            if len(w) >= 3 and w not in STOPWORDS}


def _load_sections() -> list[dict]:
    text = DICT_PATH.read_text(encoding="utf-8")
    sections = []
    for block in re.split(r"\n(?=##+ )", text):
        block = block.strip()
        if block.startswith("#"):
            title = block.splitlines()[0].lstrip("# ").strip()
            sections.append({"title": title, "text": block})
    return sections


def lookup_definitions(query: str) -> dict:
    """Looks up official business definitions (such as revenue, return rate,
    profit margin, average order value, active customer) and time rules from
    the project's data dictionary.

    Call this BEFORE writing SQL for any question that uses a business metric
    or a date range, so the SQL follows the official definition.

    Args:
        query: The metric or term to look up, for example 'return rate' or
            'revenue last month'.

    Returns:
        A dict with 'status' ('success', 'no_match' or 'error'). On success
        it has 'matches', a list of {'title', 'definition'} entries.
    """
    try:
        sections = _load_sections()
    except FileNotFoundError:
        return {"status": "error",
                "error_message": f"Data dictionary not found at {DICT_PATH}"}

    query_words = _words(query)
    scored = []
    for section in sections:
        title_hits = len(query_words & _words(section["title"]))
        body_hits = len(query_words & _words(section["text"]))
        score = 3 * title_hits + body_hits
        if score > 0:
            scored.append((score, section))

    if not scored:
        return {"status": "no_match",
                "message": "No matching definition found. State your "
                           "assumptions clearly in the answer."}

    scored.sort(key=lambda pair: pair[0], reverse=True)
    top = [s for _, s in scored[:3]]

    # Questions about dates always need the time rules
    raw_words = set(re.findall(r"[a-z]+", query.lower()))
    if raw_words & DATE_WORDS:
        time_rules = next((s for s in sections if s["title"] == "Time rules"), None)
        if time_rules and time_rules not in top:
            top.append(time_rules)

    return {
        "status": "success",
        "matches": [{"title": s["title"], "definition": s["text"]}
                    for s in top],
    }