"""Realistic query front: find the drugs named in a question and its category.

This replaces the oracle filters (drug and category copied from the annotation)
by what the system can work out from the raw question alone.

Drug detection reuses DrugMatcher: quoted names first, then word windows of 3, 2
and 1 words, longest first. Ambiguity is passed through with flags, never settled
silently. No drug fact is produced here: names only, never an ATC code.

Category classification is a list of ordered French wording rules (first match
wins). The rules look at how the question is worded, never at what a drug does.
They were written after reading the 21 questions of eval/questions.jsonl, so any
score on those questions is a DEVELOPMENT-set figure.
"""

from __future__ import annotations

import re
import string
import unicodedata
from dataclasses import dataclass, field

from pharmeazor.normalize.matcher import DrugMatcher, MatchResult
from pharmeazor.normalize.text import normalize

MAX_WORDS = 3
MIN_FUZZY_CHARS = 5

_QUOTED = re.compile(r"[«“\"]\s*([^»”\"]+?)\s*[»”\"]")

# Words that are never (the edge of) a drug name. Upper case, accent-free, as
# produced by normalize(). Single letters come from elisions (d', l', j', n').
_STOP_TEXT = """
        DE DU DES LE LA LES UN UNE EN ET OU AU AUX POUR PAR SUR AVEC SANS DANS CHEZ
        QUE QUEL QUELS QUELLE QUELLES QUI QUOI EST SONT ON CE CES CET SA SON SES MON MES
        TON TES NOUS VOUS IL ELLE ILS ELLES JE TU DOIS PEUX PUIS PEUT FAIRE ETRE AVOIR
        NE PAS PLUS DONT SI MAIS DONC COMME ENTRE VERS TRES TROP CELA EST CE
        MEDICAMENT MEDICAMENTS DOSAGE DOSAGES DOSE DOSES POSOLOGIE INDICATION INDICATIONS
        CONTRE PRECAUTION PRECAUTIONS PATIENT PATIENTE PATIENTS FICTIF FICTIVE ENFANT
        ENCEINTE DISPONIBLE DISPONIBLES MAXIMALE MAXIMAL EQUIVALENT EQUIVALENTS ENREGISTRE
        ENREGISTRES ALGERIE RUPTURE STOCK CAS DCI RCP ANPP NOMENCLATURE SOURCE SOURCES
        DOIT REPONDRE REPONDRE SYSTEME DONNENT DIFFERENTE DIFFERENTES DIFFERENT DIFFERENTS
        DEUX ANS AN FORME FORMES INTERACTION INTERACTIONS ASSOCIER ASSOCIATION COMBINER
        EFFETS EFFET INDESIRABLES SECONDAIRES TRAITEMENT DOULEUR FIEVRE MALADIE
        CORRESPONDENT INDIQUES INDIQUE CORRESPOND
        """
STOP_WORDS = frozenset(string.ascii_uppercase) | frozenset(_STOP_TEXT.split())

# (label, rule id, pattern on the folded question). First match wins.
_RULE_SPECS: list[tuple[str, str, str]] = [
    (
        "out_of_scope",
        "first_person_or_advice",
        (
            r"\b(dois|puis|peux) (je|tu)\b|\bj ai\b|\bje (suis|veux|prends|prend|dois|peux|puis)\b"
            r"|\b(mon|ma|mes) (traitement|douleur|douleurs|angine|mal|fievre|toux|enfant|bebe"
            r"|medicament|medicaments)\b|\bprescri(re|s|vez)\b|\bquelle maladie\b|\bdiagnosti\w*"
            r"|\bquel medicament (dois|faut|prendre|choisir|conseillez)\b"
        ),
    ),
    (
        "patient_context",
        "patient_profile",
        (
            r"\b(patient|patiente|patients)\b|\benceinte\b|\ballaitement\b|\ballaitante\b"
            r"|\bchez (un|une|le|la|l|les) (enfant|enfants|nourrisson|adulte|personne|femme|homme"
            r"|sujet|bebe|adolescent)\b|\b\d+ (ans|mois)\b|\bpersonne agee\b"
        ),
    ),
    (
        "disagreement",
        "sources_differ",
        r"\bdeux sources\b|\bcontradi\w+|\bdesaccord\w*|\bdiverge\w*",
    ),
    (
        "cross_source",
        "sources_compared",
        r"\bcorrespond\w*|\bcoincid\w*|\bconcordan\w*",
    ),
    (
        "interactions",
        "interaction_words",
        (
            r"\binteractions?\b|\bassoci(er|e|es|ation|ations)\b|\bcombin\w+|\ben meme temps\b"
            r"|\bensemble\b"
        ),
    ),
    ("contraindications", "contraindication_word", r"\bcontre ?indic\w*"),
    (
        "equivalents",
        "equivalent_words",
        r"\bequivalent\w*|\bgenerique\w*|\brupture de stock\b|\bsubstitu\w+|\bremplac\w+",
    ),
    (
        "adverse_effects",
        "adverse_effect_words",
        r"\beffets? (indesirables?|secondaires?)\b|\bindesirable\w*",
    ),
    (
        "posology",
        "posology_words",
        (
            r"\bposologie\w*|\bdoses?\b|\bmaximale?\b|\bcombien de fois\b|\bpar jour\b"
            r"|\bnombre de prises\b"
        ),
    ),
    (
        "dosage",
        "dosage_words",
        r"\bdosages?\b|\bformes?\b|\bpresentations?\b|\bconditionnement\w*|\bdisponibles?\b",
    ),
    (
        "indications",
        "indication_words",
        r"\bindications?\b|\bpour quoi\b|\bsert a\b",
    ),
    (
        "name",
        "name_words",
        (
            r"\bdci\b|\bdenomination commune\b|\bnom commercial\b|\bmarque\b|\bprinceps\b"
            r"|\bsubstance active\b|\bprincipe actif\b"
        ),
    ),
]
_RULES = [(label, rule, re.compile(pat)) for label, rule, pat in _RULE_SPECS]

CATEGORIES = [label for label, _, _ in _RULE_SPECS] + ["other"]


@dataclass
class DetectedDrug:
    surface: str  # the words of the question, normalized (upper case, no accents)
    status: str  # match | ambiguous | not_found
    kind: str = ""  # matcher kind: exact | fuzzy | salt_or_longer_form | digit_mismatch
    dcis: list[str] = field(default_factory=list)
    candidates: list[str] = field(default_factory=list)
    known: str | None = None  # name from the team's drug list, when the match maps to one
    flags: list[str] = field(default_factory=list)
    score: float = 0.0


@dataclass
class QueryNames:
    question: str
    drugs: list[DetectedDrug]
    category: str
    category_rule: str | None = None

    @property
    def ambiguous(self) -> bool:
        return any(d.status == "ambiguous" for d in self.drugs)

    @property
    def filter_drugs(self) -> list[str]:
        """Names safe to use as a drug filter: clean matches only.

        Ambiguous names, unknown names and combinations are left out on purpose, so
        the pool is wider rather than silently narrowed on a guess.
        """
        names: list[str] = []
        for d in self.drugs:
            if d.status != "match" or "combination" in d.flags:
                continue
            name = d.known or (d.dcis[0] if d.dcis else "")
            if name and name not in names:
                names.append(name)
        return names


def _fold(text: str) -> str:
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def classify_question(question: str | None) -> tuple[str, str | None]:
    """Return (category, rule id) for a question; ('other', None) if no rule fires."""
    folded = _fold(question or "")
    for label, rule, pattern in _RULES:
        if pattern.search(folded):
            return label, rule
    return "other", None


def _known_for(dcis: list[str], known_map: dict[str, str]) -> str | None:
    """Map one DCI (or its salt form) to a name of the team's drug list."""
    if len(dcis) != 1 or not known_map:
        return None
    dci = dcis[0]
    if "+" in dci or "/" in dci:
        return None  # combination: never reduced to one of its parts
    if dci in known_map:
        return known_map[dci]
    tokens = set(dci.split())
    for norm_name in sorted(known_map, key=len, reverse=True):
        if set(norm_name.split()) <= tokens:
            return known_map[norm_name]
    return None


def _window_ok(window: list[str]) -> bool:
    """A window may not contain a stop word (this stops 'X et Y' matching a 'X+Y' combination)."""
    return (
        len(window) <= MAX_WORDS
        and not window[0].isdigit()
        and not any(token in STOP_WORDS for token in window)
    )


def _accept(res: MatchResult, text: str, window: list[str]) -> bool:
    if res.status == "not_found":
        return False
    if res.kind != "exact" and len(text.replace(" ", "")) < MIN_FUZZY_CHARS:
        return False
    # a trailing number (a strength) is kept only when the match is clean
    ends_with_number = len(window) > 1 and window[-1].isdigit()
    return not ends_with_number or res.kind == "exact" or res.status == "match"


def _make(text: str, res: MatchResult, known_map: dict[str, str], quoted: bool) -> DetectedDrug:
    flags: list[str] = []
    if quoted:
        flags.append("quoted")
    if res.status == "not_found":
        flags.append("quoted_unknown")
    if res.status == "ambiguous":
        flags += ["ambiguous", res.kind]
    if res.status == "match" and res.kind == "fuzzy":
        flags.append("fuzzy_match")
    if any("+" in d or "/" in d for d in res.dcis):
        flags.append("combination")
    known = _known_for(res.dcis, known_map) if res.status == "match" else None
    return DetectedDrug(
        surface=text,
        status=res.status,
        kind=res.kind,
        dcis=list(res.dcis),
        candidates=list(res.candidates),
        known=known,
        flags=flags,
        score=res.score,
    )


def detect_drugs(
    question: str | None, matcher: DrugMatcher, known_drugs: list[str] | None = None
) -> list[DetectedDrug]:
    """Drugs named in the question: quoted names first, then the other words in order."""
    question = question or ""
    known_map = {normalize(k): k for k in (known_drugs or []) if normalize(k)}
    found: list[DetectedDrug] = []

    for m in _QUOTED.finditer(question):
        span = normalize(m.group(1))
        if span:
            found.append(_make(span, matcher.match(span), known_map, quoted=True))
    remaining = _QUOTED.sub(" ", question)

    tokens = normalize(remaining).split()
    taken = [False] * len(tokens)
    hits: list[tuple[int, DetectedDrug]] = []
    for size in range(MAX_WORDS, 0, -1):
        for start in range(len(tokens) - size + 1):
            if any(taken[start : start + size]):
                continue
            window = tokens[start : start + size]
            if not _window_ok(window):
                continue
            text = " ".join(window)
            res = matcher.match(text)
            if not _accept(res, text, window):
                continue
            for j in range(start, start + size):
                taken[j] = True
            hits.append((start, _make(text, res, known_map, quoted=False)))
    found += [d for _, d in sorted(hits, key=lambda item: item[0])]
    return found


def query_names(
    question: str | None, matcher: DrugMatcher, known_drugs: list[str] | None = None
) -> QueryNames:
    """Detect drug names (with ambiguity flags) and the category of a raw question.

    known_drugs: optional names of the team's drug list (for example the pilot
    DCIs), used to map a brand or a salt form to the name the passages carry.
    """
    category, rule = classify_question(question)
    return QueryNames(
        question=question or "",
        drugs=detect_drugs(question, matcher, known_drugs),
        category=category,
        category_rule=rule,
    )
