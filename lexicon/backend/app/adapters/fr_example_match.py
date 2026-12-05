"""Conservative French lexical occurrence checks (card 1621)."""
import re
from functools import lru_cache
from .. import kaikki_index

WORD = r"[^\W\d_]+"
TOKEN = re.compile(WORD + r"(?:[-\u2010\u2011]" + WORD + r")*", re.UNICODE)
CLITICS = {"je", "tu", "il", "elle", "on", "nous", "vous", "ils", "elles", "le", "la", "les", "lui", "leur", "moi", "toi", "en", "y", "ce"}

@lru_cache(maxsize=8192)
def _name(word):
    return any(e.get("pos") == "name" and e.get("word", "")[:1].isupper()
               for e in kaikki_index.lookup("fr", word) or [])

def exclusion(text, forms, own_pos):
    """Hold only sentences whose every matching occurrence is suspect.

    Whole compounds and verb enclitics remain eligible. Initial capitalization
    alone is insufficient; a known name or verb-form subject needs review.
    """
    from .local import _fr_form_verbs
    forms = {f.lower() for f in forms}
    tokens = list(TOKEN.finditer(text))
    reasons = []
    for index, match in enumerate(tokens):
        raw = match.group()
        lower = raw.lower()
        parts = re.split("[-\u2010\u2011]", lower)
        if lower not in forms:
            if not forms.intersection(parts):
                continue
            suffix = parts[1:]
            grammatical = (parts[0] in forms and "verb" in own_pos and suffix
                and all(p in CLITICS or (p == "t" and i == 0 and len(suffix) > 1)
                        for i, p in enumerate(suffix)))
            if (set(own_pos) & {"pron", "pronoun", "det"} and forms.intersection(suffix)
                    and suffix and all(p in CLITICS or p == "t" for p in suffix)
                    and _fr_form_verbs(parts[0])):
                grammatical = True
            if parts[0] in forms and suffix in (["ci"], ["l\u00e0"]):
                grammatical = True
            if not grammatical:
                reasons.append("compound")
                continue
            return None  # grammatical hyphenation is positive usage evidence
        if raw[:1].isupper() and "name" not in own_pos:
            start = index == 0 or bool(re.search(r"[.!?]\s*$", text[:match.start()]))
            nxt = tokens[index + 1].group().lower() if index + 1 < len(tokens) else ""
            if _name(parts[0]) or not start or ("verb" in own_pos and _fr_form_verbs(nxt)):
                reasons.append("proper_or_uncertain")
                continue
        return None
    return '+'.join(sorted(set(reasons))) if reasons else None
