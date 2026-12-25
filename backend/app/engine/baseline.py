"""Rules baseline: a review engine with no AI (ADR-07).

Why it exists
- The app works offline, for free, on any contract (demos, CI, no cloud account needed).
- It is the yardstick in the evaluation: "the LLM beats a keyword-and-regex baseline by X F1"
  is a far stronger claim than an accuracy number on its own.

How it works
- Extract: split the candidate passages into sentences, score each by playbook keyword hits
  (phrases count double), and return the best sentence plus up to two following sentences that
  also hit. The text is sliced straight from the contract, so it is always verbatim.
- Classify: one small rule set per clause code, written against playbook v1.0 thresholds
  (for example "cap below 6 months' fees is a red flag").

Known limits (by design): the rules do not read the playbook text, so if Counsel changes a
threshold in a new playbook version, only the LLM engine adapts. Party detection relies on
common role words (Buyer, Customer, Supplier, Vendor...). Anything the rules cannot decide is
reported as D2 "needs reviewer judgment" rather than guessed.
"""

import re
from collections.abc import Callable

from ..parsing import Chunk
from ..playbook import PlaybookClause
from ..retrieval import keyword_weight, phrase_pattern
from .types import ClassificationOutput, ExtractionOutput

BASELINE_VERSION = "rules-baseline-v1"

BUYER = r"buyer|customer|purchaser|northfield|client"
SUPPLIER = r"supplier|vendor|seller|contractor|service provider|provider|consultant|manufacturer|licensor"

# --------------------------------------------------------------------------- extraction

_BOUNDARY = re.compile(r"(?<=[.;!?])\s+(?=[A-Z0-9(\"'“])|\n[ \t]*\n")
_MIN_UNIT = 25  # skip bare headings and fragments


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """Sentence-like units as (start, end) offsets into `text`, so slices stay verbatim."""
    spans: list[tuple[int, int]] = []

    def add(start: int, end: int) -> None:
        segment = text[start:end]
        stripped = segment.strip()
        if len(stripped) >= _MIN_UNIT:
            lead = len(segment) - len(segment.lstrip())
            spans.append((start + lead, start + lead + len(stripped)))

    start = 0
    for match in _BOUNDARY.finditer(text):
        add(start, match.start())
        start = match.end()
    add(start, len(text))
    return spans


class BaselineExtractor:
    def extract(self, clause: PlaybookClause, candidates: list[Chunk]) -> ExtractionOutput:
        patterns = [(phrase_pattern(k), keyword_weight(k)) for k in clause.keywords]
        best: tuple[int, str] | None = None
        for chunk in candidates:
            spans = sentence_spans(chunk.text)
            scores = [sum(len(p.findall(chunk.text[a:b])) * w for p, w in patterns) for a, b in spans]
            for i, score in enumerate(scores):
                if score > 0 and (best is None or score > best[0]):
                    j = i
                    while j + 1 < len(spans) and scores[j + 1] > 0 and j - i < 2:
                        j += 1
                    best = (score, chunk.text[spans[i][0] : spans[j][1]])
        if best is None:
            return ExtractionOutput(found=False, source_text="", confidence=0.0)
        score, text = best
        return ExtractionOutput(found=True, source_text=text, confidence=round(min(0.9, 0.35 + 0.1 * score), 2))


# --------------------------------------------------------------------------- helpers

_NUM_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "twenty-four": 24, "thirty": 30, "thirty-six": 36, "forty": 40, "forty-five": 45,
    "fifty": 50, "sixty": 60, "seventy-five": 75, "ninety": 90, "hundred": 100,
}


def durations(text: str, unit: str) -> list[int]:
    """Numbers attached to a unit: 'three (3) months', '12 months', 'twenty-four months', '1-year'."""
    pattern = re.compile(
        r"\b(?:(\d{1,4})|([a-z]+(?:-[a-z]+)?))[\s-]*(?:\((\d{1,4})\)[\s-]*)?"
        r"(?:calendar[\s-]+|business[\s-]+|consecutive[\s-]+|full[\s-]+)?" + unit + r"s?\b",
        re.IGNORECASE,
    )
    values = []
    for digits, word, paren in pattern.findall(text):
        if paren:
            values.append(int(paren))
        elif digits:
            values.append(int(digits))
        elif word and word.lower() in _NUM_WORDS:
            values.append(_NUM_WORDS[word.lower()])
    return values


_MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*(million|billion|mm\b|m\b)?", re.IGNORECASE)
_MONEY_WORDS = re.compile(r"\b(" + "|".join(_NUM_WORDS) + r")\s+million\b", re.IGNORECASE)


def amounts(text: str) -> list[float]:
    values = []
    for number, scale in _MONEY.findall(text):
        value = float(number.replace(",", ""))
        scale = scale.lower()
        if scale in ("million", "mm", "m"):
            value *= 1_000_000
        elif scale == "billion":
            value *= 1_000_000_000
        values.append(value)
    for word in _MONEY_WORDS.findall(text):
        values.append(_NUM_WORDS[word.lower()] * 1_000_000)
    return values


def _norm(text: str) -> str:
    text = text.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'}))
    return re.sub(r"\s+", " ", text).strip().lower()


US_STATES = [
    "new hampshire", "new jersey", "new mexico", "new york", "north carolina", "north dakota",
    "south carolina", "south dakota", "west virginia", "rhode island", "district of columbia",
    "alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut", "delaware",
    "florida", "georgia", "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas", "kentucky",
    "louisiana", "maine", "maryland", "michigan", "minnesota", "mississippi", "missouri", "montana",
    "nebraska", "nevada", "ohio", "oklahoma", "oregon", "pennsylvania", "tennessee", "texas", "utah",
    "vermont", "virginia", "washington", "wisconsin", "wyoming",
]
FOREIGN = (
    r"england|wales|united kingdom|scotland|ireland|ontario|british columbia|quebec|canada|singapore|"
    r"india|germany|france|china|hong kong|japan|switzerland|netherlands|australia|mexico|bermuda|"
    r"cayman|israel|sweden|korea|brazil|luxembourg|spain|italy"
)

Rule = Callable[[str], tuple[str, str]]


# --------------------------------------------------------------------------- rules

def _c1_liability(t: str) -> tuple[str, str]:
    unlimited = re.search(
        r"\bunlimited\b|\buncapped\b|without (any )?limit|no limit(ation)? (on|of|to) (its |the |their )?liability", t
    )
    if unlimited and not re.search(r"shall not exceed|in no event", t):
        return "D3", "Liability appears to be unlimited."
    months = durations(t, "month")
    if months:
        m = min(months)
        if m < 6:
            return "D3", f"Liability is capped at {m} months' fees, below the 6-month red-flag threshold."
        if m >= 12:
            if re.search(r"\b(each|either|neither) party\b|\bthe parties\b", t):
                return "D0", f"Mutual cap at {m} months' fees, matching the preferred position."
            return "D2", f"Cap at {m} months' fees, but it is not clearly mutual."
        return "D2", f"Cap at {m} months' fees: between the red flag (6) and the preferred position (12)."
    if re.search(
        r"total (fees|amounts?|consideration|contract (price|value))|contract value|"
        r"(fees|amounts) (paid|payable)( or payable)?( by \w+)? (under|pursuant to) this agreement",
        t,
    ):
        return "D1", "Cap tied to the total contract value (fallback position)."
    if amounts(t):
        return "D2", "Cap is a fixed dollar amount; compare it with the contract value."
    return "D2", "Liability language found, but the cap could not be determined."


def _c2_termination(t: str) -> tuple[str, str]:
    if not re.search(r"for convenience|without cause|for any reason|for no reason", t):
        return "D2", "Termination language found, but no termination-for-convenience right was identified."
    buyer = re.search(rf"\b({BUYER}|either party|each party)\b[^.;]{{0,80}}\bmay\b[^.;]{{0,60}}\bterminate", t)
    supplier = re.search(rf"\b({SUPPLIER})\b[^.;]{{0,80}}\bmay\b[^.;]{{0,60}}\bterminate", t)
    if supplier and not buyer:
        return "D3", "Only the supplier can terminate for convenience."
    if not buyer:
        return "D2", "A termination-for-convenience right exists, but it is unclear who holds it."
    days = durations(t, "day") + [m * 30 for m in durations(t, "month")]
    if not days:
        return "D2", "Northfield can terminate for convenience, but the notice period is unclear."
    n = min(days)
    if n <= 30:
        return "D0", f"Northfield may terminate for convenience on {n} days' notice."
    if n <= 90:
        return "D1", f"Northfield may terminate for convenience on {n} days' notice (fallback range)."
    return "D2", f"Notice period of {n} days is longer than the 90-day fallback."


def _c3_renewal(t: str) -> tuple[str, str]:
    if re.search(
        r"(shall|will) not (be )?(automatically )?renew|not renew automatically|no automatic renewal|"
        r"(only|solely) (by|upon) (the )?mutual (written )?agreement|renewal requires the mutual",
        t,
    ):
        return "D0", "No automatic renewal; renewal needs mutual agreement."
    if not re.search(r"automatic(ally)?\s+renew|renew(s|ed)?\s+automatically|auto-?renew|evergreen|successive", t):
        return "D2", "Renewal terms found, but automatic renewal could not be confirmed."
    years, months, days = durations(t, "year"), durations(t, "month"), durations(t, "day")
    if years:
        term = max(years) * 12
    elif months:
        term = max(months) if days else months[0]
    else:
        term = None
    notice = min(days) if days else (min(months) * 30 if years and months else None)
    problems = []
    if term is not None and term > 12:
        problems.append(f"renews for {term} months at a time")
    if notice is not None and notice < 30:
        problems.append(f"non-renewal notice is only {notice} days")
    if problems:
        return "D3", "Auto-renewal red flag: " + " and ".join(problems) + "."
    if term is not None and term <= 12 and notice is not None and notice >= 60:
        return "D1", f"Auto-renews for {term} months with {notice} days' notice (fallback)."
    return "D2", "Auto-renews, but the term or notice period is outside the fallback range or unclear."


def _c4_governing_law(t: str) -> tuple[str, str]:
    if "massachusetts" in t:
        return "D0", "Massachusetts law, the preferred position."
    for state in US_STATES:
        if re.search(rf"\b{state}\b", t):
            return "D1", f"{state.title()} law: a US state (fallback)."
    if re.search(r"laws of the united states|federal law", t):
        return "D1", "US law (fallback)."
    if re.search(rf"\b({FOREIGN})\b", t):
        return "D3", "Non-US governing law."
    return "D2", "Governing law could not be determined."


def _c5_ip(t: str) -> tuple[str, str]:
    buyer_owns = re.search(
        rf"(property|owned|ownership) (solely |exclusively )?(of|by) ({BUYER})|"
        rf"\b({BUYER})\b (shall|will) (solely |exclusively )?own|vests? (solely |exclusively )?in ({BUYER})|"
        rf"assigns? to ({BUYER})|work(s)? made for hire",
        t,
    )
    supplier_owns = re.search(
        rf"\b({SUPPLIER})\b[^.;]{{0,40}}\b(shall |will )?(retain|retains|own|owns)\b|(property|owned) (solely |exclusively )?(of|by) ({SUPPLIER})",
        t,
    )
    licensed = "license" in t
    perpetual = re.search(r"perpetual|irrevocable", t)
    royalty_free = re.search(r"royalty[- ]free|fully[- ]paid", t)
    if buyer_owns and not supplier_owns:
        return "D0", "Northfield owns the deliverables."
    if supplier_owns and licensed and perpetual and royalty_free:
        return "D1", "Supplier keeps ownership, but Northfield gets a perpetual, royalty-free license (fallback)."
    if supplier_owns and not licensed:
        return "D3", "Supplier owns the deliverables and no license to Northfield was found."
    if licensed and perpetual:
        return "D1", "Northfield receives a perpetual license (fallback)."
    return "D2", "IP ownership terms are unclear; reviewer judgment needed."


def _c6_warranty(t: str) -> tuple[str, str]:
    months = durations(t, "month") + [y * 12 for y in durations(t, "year")]
    if months:
        m = max(months)
        if m >= 24:
            return "D0", f"Warranty of {m} months meets the 24-month preferred position."
        if m >= 12:
            return "D1", f"Warranty of {m} months is in the 12-24 month fallback range."
        return "D3", f"Warranty of {m} months is under the 12-month red-flag threshold."
    if re.search(r"\bas[- ]is\b|disclaim", t):
        return "D3", "Warranties appear to be disclaimed."
    return "D2", "Warranty found, but its duration could not be determined."


def _c7_assignment(t: str) -> tuple[str, str]:
    supplier_free = re.search(
        rf"\b({SUPPLIER})\b[^.;]{{0,40}}\bmay\s+(freely\s+)?(assign|transfer)\b[^.;]{{0,160}}\bwithout\b[^.;]{{0,60}}\bconsent",
        t,
    ) or re.search(rf"\b({SUPPLIER})\b[^.;]{{0,40}}\bmay\s+(freely\s+)?(assign|transfer)\b(?![^.;]*\bconsent)", t)
    if supplier_free:
        return "D3", "The supplier may assign the agreement without Northfield's consent."
    if re.search(rf"\b({BUYER})\b[^.;]{{0,40}}\b(may|shall) not\b[^.;]{{0,20}}\bassign\b(?![^.;]*\bconsent)", t):
        return "D3", "Northfield cannot assign the agreement at all."
    supplier_restricted = re.search(
        rf"\b({SUPPLIER})\b[^.;]{{0,40}}\b(may|shall) not\b[^.;]{{0,30}}\bassign\b[^.;]*\bconsent", t
    )
    buyer_affiliates = re.search(rf"\b({BUYER})\b[^.;]{{0,40}}\bmay\s+assign\b[^.;]{{0,120}}\baffiliate", t)
    mutual = re.search(
        r"\b(neither|no) party\b[^.;]{0,40}\b(may|shall)\b[^.;]{0,30}\bassign\b[^.;]*\bconsent|"
        r"\b(either|each) party\b[^.;]{0,40}\b(may|shall) not\b[^.;]{0,30}\bassign\b[^.;]*\bconsent",
        t,
    )
    if supplier_restricted and buyer_affiliates:
        return "D0", "Supplier needs Northfield's consent to assign; Northfield may assign to affiliates."
    if mutual or supplier_restricted:
        return "D1", "Assignment needs the other party's consent (fallback)."
    return "D2", "Assignment terms are unclear; reviewer judgment needed."


_AUDIT_VERB = r"\b(may|shall have the right to|has the right to|is entitled to)\b[^.;]{0,30}\b(audit|inspect|examine)"


def _c8_audit(t: str) -> tuple[str, str]:
    if not re.search(r"\baudit|\binspect|\bexamine", t):
        return "D2", "No audit right was identified in this passage."
    buyer_right = re.search(rf"\b({BUYER})\b[^.;]{{0,60}}{_AUDIT_VERB}", t)
    supplier_right = re.search(rf"\b({SUPPLIER})\b[^.;]{{0,60}}{_AUDIT_VERB}", t)
    if supplier_right and not buyer_right:
        return "D3", "Only the supplier has an audit right; Northfield has none."
    once = re.search(
        r"once (per|in any|each|every|a) (calendar |contract )?(year|twelve|12)|\bannual(ly)?\b|"
        r"per (calendar )?year|(twelve|12)[- ]month period",
        t,
    )
    days = durations(t, "day")
    if once and days and min(days) >= 30:
        return "D1", f"Audit limited to once per year with {min(days)} days' notice (fallback)."
    if once or re.search(r"reasonable (prior |advance )?(written )?notice", t):
        return "D0", "Northfield may audit on reasonable notice."
    return "D2", "Audit right found, but its frequency or notice terms are unclear."


def _c9_insurance(t: str) -> tuple[str, str]:
    found = amounts(t)
    if not found:
        if re.search(r"not (be )?required to (maintain|carry)|no insurance", t):
            return "D3", "No insurance obligation."
        return "D2", "Insurance clause found, but coverage amounts could not be determined."
    top = max(found)
    if top >= 5_000_000:
        return "D0", f"Coverage of ${top:,.0f} meets the $5M preferred minimum."
    if top >= 2_000_000:
        return "D1", f"Coverage of ${top:,.0f} is in the $2M-$5M fallback range."
    return "D3", f"Coverage of ${top:,.0f} is below the $2M red-flag threshold."


def _c10_liquidated_damages(t: str) -> tuple[str, str]:
    if "liquidated damages" not in t:
        return "D2", "Damages language found, but no liquidated damages were identified."

    def pays(party: str):
        return re.search(
            rf"\b({party})\b[^.;]{{0,80}}\b(shall|will|must|agrees to)\s+pay\b[^.;]{{0,80}}liquidated damages", t
        ) or re.search(rf"liquidated damages[^.;]{{0,80}}\b(payable|paid)\s+by\s+(the\s+)?({party})\b", t)

    buyer, supplier = pays(BUYER), pays(SUPPLIER)
    mutual = re.search(r"\b(each|either) party\b[^.;]{0,80}liquidated damages", t)
    capped = re.search(r"\bcap(ped)?\b|not (to )?exceed|\bmaximum\b|in no event[^.;]*exceed", t)
    if supplier and not buyer and not mutual:
        return "D0", "Liquidated damages are payable only by the supplier."
    if mutual or buyer:
        if mutual and capped:
            return "D1", "Liquidated damages are mutual and capped (fallback)."
        if not capped:
            return "D3", "Northfield may owe uncapped liquidated damages."
        return "D3", "Liquidated damages are one-sided against Northfield."
    return "D2", "Liquidated damages found, but who pays them is unclear."


RULES: dict[str, Rule] = {
    "C1": _c1_liability,
    "C2": _c2_termination,
    "C3": _c3_renewal,
    "C4": _c4_governing_law,
    "C5": _c5_ip,
    "C6": _c6_warranty,
    "C7": _c7_assignment,
    "C8": _c8_audit,
    "C9": _c9_insurance,
    "C10": _c10_liquidated_damages,
}


class BaselineClassifier:
    def classify(self, clause: PlaybookClause, source_text: str, page_no: int) -> ClassificationOutput:
        rule = RULES.get(clause.code)
        if rule is None:
            level, why = "D2", "No baseline rule exists for this clause type; reviewer judgment needed."
        else:
            level, why = rule(_norm(source_text))
        return ClassificationOutput(
            deviation_level=level,  # type: ignore[arg-type]
            rationale=f"Rules baseline: {why}",
            negotiation_point="" if level == "D0" else f"Ask for the preferred position: {clause.preferred.strip()}",
        )
