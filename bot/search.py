"""Help-centre search, the same for both bots: BM25 over whole pages (they're short).

Plain keyword search keeps the sample free of an embedding service. A real
help centre usually uses embeddings; the tests don't depend on which.
"""

import math
import re

from acme.world import help_pages

PAGES = help_pages()
_WORD = re.compile(r"[a-z0-9]+")
_STOP = set("a an and are as at be by can do does for from how i if in is it my of on or "
            "the to what when where which who why will with you your we our me".split())


def _terms(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if w not in _STOP]


_DOCS = {pid: _terms(text) for pid, text in PAGES.items()}
_AVG = sum(len(d) for d in _DOCS.values()) / len(_DOCS)
_DF: dict[str, int] = {}
for _d in _DOCS.values():
    for _t in set(_d):
        _DF[_t] = _DF.get(_t, 0) + 1


def search(query: str, k: int = 3) -> list[str]:
    """Ids of the k best-matching pages."""
    n, scores = len(_DOCS), {}
    for pid, doc in _DOCS.items():
        s = 0.0
        for t in set(_terms(query)):
            f = doc.count(t)
            if f:
                idf = math.log(1 + (n - _DF[t] + 0.5) / (_DF[t] + 0.5))
                s += idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * len(doc) / _AVG))
        if s:
            scores[pid] = s
    return sorted(scores, key=scores.get, reverse=True)[:k]
