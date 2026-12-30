"""Names and words to expect, so the recogniser writes them as the person does.

They come from what the person wrote and from their documents, and are only used on this computer.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Iterable, List

MOST_OWN, MOST_FOUND = 40, 20  # a long list of words that never come up makes the rest worse
_NAME = re.compile(r"[^\W_][\w&'’+#.-]*", re.UNICODE)
_NUMBERED = re.compile(r"(?=.*[A-Za-z])(?=.*\d)[A-Za-z][\w.-]*")
_ENDS = re.compile(r"[.!?:;•|\n]\s*[\W_]*$")
_USUAL = frozenset("""
a an and are as at be but by can did do does for from had has have he her his how i if in is it its me my no not of
on or our she so that the their them then there these they this to was we were what when where which who why will
with would you your mr mrs ms dr january february march april may june july august september october november december
jan feb mar apr jun jul aug sep sept oct nov dec monday tuesday wednesday thursday friday saturday sunday
about achievements address awards background career certifications contact curriculum education email experience goals
history interests job languages location name objective phone present profile projects qualifications references
responsibilities resume résumé role skills summary title training university vitae volunteer work
""".split())


def written(text: str) -> List[str]:
    """The person's own list, one after a comma or on a line of its own."""
    parts = (" ".join(part.split())[:40] for part in re.split(r"[,;\n]", text))
    return list(dict.fromkeys(part for part in parts if part))[:MOST_OWN]


def found(texts: Iterable[str], most: int = MOST_FOUND) -> List[str]:
    """Names, abbreviations and the like, the ones that come up most first."""
    counts: Counter = Counter()
    small = set()
    for text in texts:
        for match in _NAME.finditer(text):
            word = match.group().strip(".-'’")
            starts = match.start() == 0 or bool(_ENDS.search(text[max(0, match.start() - 6):match.start()]))
            if word.islower():
                small.add(word)
            if not 2 <= len(word) <= 30 or word.lower() in _USUAL or word.isdigit():
                continue
            odd = any(letter.isupper() for letter in word[1:]) or bool(_NUMBERED.fullmatch(word))
            if odd or word[0].isupper() and not starts:
                counts[word] += 2 if odd else 1
    return [word for word, _ in counts.most_common() if word.lower() not in small][:most]


def sentence(words: List[str]) -> str:
    """The recogniser follows a sentence better than a bare list."""
    if not words:
        return ""
    *others, last = words
    return f"We are talking about {', '.join(others)} and {last}." if others else f"We are talking about {last}."
