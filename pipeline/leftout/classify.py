"""Rule-based detection of common exclusion categories in trial eligibility text.

Each trial gets one record per category: whether the trial restricts that
group, whether the restriction is conditional ("unless ...", "... are
eligible if ..."), whether kidney and liver rules give an objective threshold
(defined) or not (vague), and the matched criterion text as evidence.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .criteria import Item, split_items

I = re.I

CATEGORIES = [
    "age_upper", "kidney", "liver", "hiv", "hepatitis", "prior_cancer",
    "brain_mets", "performance", "weight", "psychiatric", "substance",
    "pregnancy", "language",
]

LABELS = {
    "age_upper": "Upper age limit",
    "kidney": "Kidney function",
    "liver": "Liver function",
    "hiv": "HIV",
    "hepatitis": "Hepatitis B or C",
    "prior_cancer": "Prior or concurrent cancer",
    "brain_mets": "Brain metastases",
    "performance": "Performance status (ECOG 0-1 only)",
    "weight": "Body weight or BMI",
    "psychiatric": "Psychiatric history",
    "substance": "Substance use",
    "pregnancy": "Pregnancy or breastfeeding",
    "language": "Language",
}

PATTERNS: dict[str, list[re.Pattern]] = {
    "kidney": [
        re.compile(r"\beGFR\b|\bGFR\b|\bCrCl\b|\bCLcr\b|\bCrCL\b"),  # case-sensitive: never match EGFR (the gene)
        re.compile(r"creatinine|glomerular|dialysis|"
                   r"(renal|kidney)\s+(?:(?:and|or|/|,)\s*(?:hepatic|liver)\s+)?"  # "kidney and liver dysfunction"
                   r"(function|insufficiency|impairment|failure|disease|dysfunction)", I),
        # Generic "adequate organ function" names no organ: it counts only when the
        # item itself names the kidney, e.g. "adequate organ function (renal/hepatic)".
        re.compile(r"adequate\s+(?:\w+[\s,]+){0,6}?(renal|kidney)\s+function", I),
        re.compile(r"organ\s+function[^.;]{0,60}?\b(renal|kidney)\b", I),
        # Proteinuria criteria. Untested for false flags: every trial in the
        # lung-cancer sample that mentions urine protein is labelled kidney = 1.
        re.compile(r"proteinuria|albuminuria|urine\s+protein|urinary\s+protein|\bUPCR\b|\bUACR\b", I),
    ],
    "liver": [
        re.compile(r"bilirubin|transaminase|aminotransferase|\bSGOT\b|\bSGPT\b|cirrhosis|child[- ]pugh|"
                   r"(hepatic|liver)\s+(?:(?:and|or|/|,)\s*(?:renal|kidney)\s+)?"  # "liver and kidney dysfunction"
                   r"(function|impairment|insufficiency|failure|dysfunction|disease)", I),
        re.compile(r"\b(AST|ALT)\b"),
        re.compile(r"adequate\s+(?:\w+[\s,]+){0,6}?(hepatic|liver)\s+function", I),
        re.compile(r"organ\s+function[^.;]{0,60}?\b(hepatic|liver)\b", I),
    ],
    "hiv": [re.compile(r"\bHIV\b|human immunodeficiency virus", I), re.compile(r"\bAIDS\b")],
    "hepatitis": [re.compile(r"hepatitis\s*(B|C)\b|\bHBV\b|\bHCV\b|HBsAg|\bHBcAb|viral hepatitis", I)],
    "prior_cancer": [
        re.compile(r"\b(other|another|second(?:ary)?|additional|concurrent|concomitant|coexisting|prior|previous|current|"
                   r"history of(?: an?)?|active)[\s/,]+(?:[a-z]+[\s/,]+){0,2}?(malignan\w*|cancers?|neoplasms?)\b"
                   r"(?!\s*(therapy|therapies|treatment|drug|agent|medication|regimen|surgery|chemotherapy|immunotherapy|vaccine))", I),
        re.compile(r"malignan\w*\s+(?:diseases?\s+|tumou?rs?\s+|neoplasms?\s+)?(?:\(\s*)?(other than|besides|apart from|except|within|"
                   r"in the (last|past|previous)|diagnosed within)", I),
        re.compile(r"\b(other|another|additional|co-?existing)\s+(?:(?!for\b|of\b|with\b|to\b|the\b|in\b|than\b)[a-z-]+[\s/,]+){0,5}?"
                   r"malignan\w*", I),
        re.compile(r"\bhistory\b[^.;]{0,40}\bof\s+(?:an?\s+)?(?:invasive\s+|other\s+)?malignan", I),
    ],
    "brain_mets": [
        re.compile(r"(brain|CNS|central nervous system|cerebral|intracranial|leptomeningeal)\s+"
                   r"(?:\(CNS\)\s+)?"  # "central nervous system (CNS) metastases"
                   r"(metasta|involvement|lesion|disease|mets\b|carcinomatosis)", I),
        re.compile(r"metasta\w*\s+(to|in|of)\s+(?:the\s+)?(brain|central nervous system|CNS)", I),
    ],
    "performance": [re.compile(r"\bECOG\b|\bECGO\b|eastern cooperative|karnofsky|\bKPS\b|performance status|\bWHO PS\b", I)],
    "weight": [re.compile(r"\bBMI\b|body mass index|body weight|\bweigh(s|t|ing)?\b\s*(of\s*)?(>|<|≥|≤|more|less|over|under|at least)", I)],
    "psychiatric": [re.compile(r"psychiatric|mental (illness|disorder|health (condition|disorder))|"
                               r"schizophreni|bipolar|psychos[ie]s|psychotic|suicid", I)],
    "substance": [re.compile(r"substance\s+(ab)?use|drug\s+(abuse|addiction|dependence)|alcohol\w*\s*"
                             r"(abuse|dependence|use disorder|addiction)|alcoholism|illicit drug", I)],
    "pregnancy": [re.compile(r"pregnan|breast[- ]?feed|lactat|nursing (women|mothers|mother)", I)],
    "language": [
        re.compile(r"\b(speak|read|understand|write|fluent|literate)\w*\b[^.;]{0,40}\b(english|spanish|french|german|"
                   r"chinese|mandarin|japanese|korean|dutch|italian|portuguese|local language)", I),
        re.compile(r"(english|spanish|french|german)[- ]speaking|non[- ]english", I),
    ],
}

# Categories that, when they appear in an INCLUSION criterion, restrict entry
# (e.g. "creatinine clearance >= 60 mL/min", "ECOG 0-1").
INCLUSION_RESTRICTIVE = {"kidney", "liver", "performance", "weight", "pregnancy", "language"}

NEGATION = re.compile(r"\b(no|not|without|negative|free of|absence of|none|must not|exclud\w*|non-?)\b", I)
ALLOW = re.compile(r"\b(is|are|will be|may be)\s+(eligible|allowed|permitted|included|acceptable)\b|"
                   r"\bmay (enroll|participate|be enrolled)\b|\bare not excluded\b|\bpermitted\b|\b(is|are)\s+(permissible|acceptable)\b", I)
CONDITIONAL = re.compile(r"\bunless\b|\bexcept\b|with the exception|\bprovided (that)?\b|\bif (they|the|patients|subjects|participants)\b", I)
UNTREATED = re.compile(r"untreated|\bactive\b|\bsymptomatic|progress|unstable|uncontrolled|\bnew\b|requir\w* (steroid|corticosteroid)", I)

ULN_NUM = re.compile(r"(\d+(?:\.\d+)?)\s*(?:x|×|times|X|\*)?\s*(?:the\s+)?(?:institutional\s+)?(?:ULN|UNL|upper (?:normal )?limit)", I)
RENAL_NUM = re.compile(r"(\d+(?:\.\d+)?)\s*(?:mL|ml)\s*/\s*min", I)
LAB_NUM = re.compile(r"\d+(?:\.\d+)?\s*(?:mg/dL|mg/dl|µmol/L|umol/L|μmol/L|mmol/L)", I)
CLEARANCE = re.compile(r"(?i:creatinine clearance|glomerular)|\bCrCl\b|\bCLcr\b|\bCrCL\b|\beGFR\b|\bGFR\b")

_PS = r"(?:ECOG|ECGO|performance status|\bPS\b)"  # ECGO: common transposition in registry text
ECOG_RANGE = re.compile(_PS + r"[^.;]{0,40}?\b([0-4])\s*(?:-|–|to|or|and|,)\s*([0-4])(?:\s*,?\s*(?:or|and)?\s*([0-4])\b)?", I)
ECOG_LE = re.compile(_PS + r"[^.;]{0,30}?(?:≤|<=|=<|less than or equal to|of at most)\s*([0-4])", I)
ECOG_LT = re.compile(_PS + r"[^.;]{0,30}?(?:<|less than)\s*([0-4])", I)
ECOG_GE = re.compile(_PS + r"[^.;]{0,30}?(?:≥|>=|=>|greater than or equal to|of at least)\s*([0-4])", I)
ECOG_GT = re.compile(_PS + r"[^.;]{0,30}?(?:>|greater than)\s*([0-4])", I)
KPS_GE = re.compile(r"(?:karnofsky|\bKPS\b)[^.;]{0,30}?(?:≥|>=|of at least|greater than or equal to)\s*(\d{2,3})", I)

AGE_TEXT_UPPER = re.compile(r"\b(?:age|aged)\s*(?:>|≥|>=|over|older than|above)\s*(\d{2})|"
                            r"\b(\d{2})\s*years(?: of age)?\s*(?:or|and)\s*(?:older|above|over)", I)
AGE_UNITS = {"year": 1.0, "month": 1 / 12, "week": 1 / 52, "day": 1 / 365}


@dataclass
class Finding:
    present: bool = False
    conditional_only: bool = False
    vague: bool | None = None          # kidney/liver: no objective threshold
    detail: dict = field(default_factory=dict)
    evidence: list[str] = field(default_factory=list)


def parse_age_years(value: str | None) -> float | None:
    if not value:
        return None
    m = re.match(r"\s*(\d+(?:\.\d+)?)\s*(year|month|week|day)", value, I)
    if not m:
        return None
    return float(m.group(1)) * AGE_UNITS[m.group(2).lower()]


def _matches(cat: str, text: str) -> bool:
    return any(p.search(text) for p in PATTERNS[cat])


def _counts_as_restriction(cat: str, item: Item) -> tuple[bool, bool]:
    """Return (restricts, conditional) for a category mention in one item."""
    t = item.text
    if item.section == "exclusion":
        if ALLOW.search(t) or CONDITIONAL.search(t):
            if cat == "brain_mets" and not UNTREATED.search(t):
                return False, False
            return True, True
        return True, False
    # inclusion or unknown section
    if ALLOW.search(t) and not NEGATION.search(t):
        return False, False
    if cat in INCLUSION_RESTRICTIVE:
        return True, bool(CONDITIONAL.search(t))
    if NEGATION.search(t):
        return True, bool(CONDITIONAL.search(t))
    return False, False


def _max_ecog_allowed(item: Item) -> int | None:
    t = item.text
    if item.section == "exclusion":
        m = ECOG_GE.search(t)
        if m:
            return int(m.group(1)) - 1
        m = ECOG_GT.search(t)
        if m:
            return int(m.group(1))
        return None
    m = ECOG_RANGE.search(t)
    if m:
        nums = [int(x) for x in m.groups() if x is not None]
        return max(nums)
    m = ECOG_LE.search(t)
    if m:
        return int(m.group(1))
    m = ECOG_LT.search(t)
    if m:
        return int(m.group(1)) - 1
    m = KPS_GE.search(t)
    if m:
        k = int(m.group(1))
        return 1 if k >= 70 else 2 if k >= 50 else 3
    return None


def classify_trial(study: dict) -> dict:
    """Classify one ClinicalTrials.gov study record (API v2 JSON)."""
    ps = study.get("protocolSection", {})
    elig = ps.get("eligibilityModule", {})
    items = split_items(elig.get("eligibilityCriteria"))
    findings = {c: Finding() for c in CATEGORIES}

    # Upper age from the structured field first.
    max_age = parse_age_years(elig.get("maximumAge"))
    if max_age is not None and max_age < 100:
        f = findings["age_upper"]
        f.present = True
        f.detail["max_age_years"] = round(max_age, 1)
        f.evidence.append(f"maximumAge: {elig.get('maximumAge')}")

    kidney_defined = liver_defined = False
    ecog_max: int | None = None

    for item in items:
        t = item.text
        for cat in CATEGORIES:
            if cat == "age_upper":
                if item.section == "exclusion" and AGE_TEXT_UPPER.search(t):
                    f = findings[cat]
                    f.present = True
                    f.evidence.append(t)
                continue
            if not _matches(cat, t):
                continue
            if cat == "performance":
                mx = _max_ecog_allowed(item)
                if mx is not None:
                    ecog_max = mx if ecog_max is None else min(ecog_max, mx)
                    findings[cat].evidence.append(t)
                continue
            restricts, conditional = _counts_as_restriction(cat, item)
            if not restricts:
                findings[cat].detail.setdefault("allowance_text", []).append(t)
                continue
            f = findings[cat]
            if not f.present:
                f.conditional_only = conditional
            elif not conditional:
                f.conditional_only = False
            f.present = True
            f.evidence.append(t)
            if cat == "kidney":
                nums = [float(x) for x in RENAL_NUM.findall(t)]
                if nums or ULN_NUM.search(t) or LAB_NUM.search(t):
                    kidney_defined = True
                if CLEARANCE.search(t):
                    f.detail["uses_clearance_or_egfr"] = True
                    if nums:
                        prev = f.detail.get("min_clearance_ml_min")
                        val = min(nums)
                        f.detail["min_clearance_ml_min"] = val if prev is None else max(prev, val)
                elif re.search(r"creatinine", t, I):
                    f.detail["uses_serum_creatinine"] = True
                if re.search(r"dialysis", t, I):
                    f.detail["mentions_dialysis"] = True
            elif cat == "liver":
                if ULN_NUM.search(t) or LAB_NUM.search(t) or re.search(r"child[- ]pugh\s*(class\s*)?[ABC]", t, I):
                    liver_defined = True
            elif cat == "brain_mets":
                if not UNTREATED.search(t):
                    f.detail["excludes_any_brain_mets"] = True

    if ecog_max is not None:
        f = findings["performance"]
        f.detail["max_ecog_allowed"] = ecog_max
        f.present = ecog_max <= 1
    if findings["kidney"].present:
        findings["kidney"].vague = not kidney_defined
    if findings["liver"].present:
        findings["liver"].vague = not liver_defined
    if findings["brain_mets"].present:
        findings["brain_mets"].detail.setdefault("excludes_any_brain_mets", False)

    return {
        "nct_id": ps.get("identificationModule", {}).get("nctId"),
        "has_sections": any(i.section == "exclusion" for i in items),
        "n_items": len(items),
        "findings": {c: f.__dict__ for c, f in findings.items()},
    }
