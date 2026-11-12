"""Check the judge against a person's grades, before its labels are trusted.

    python calibrate.py sample results/<run>     # writes grading/sheet.md (30 answers to grade)
    python calibrate.py score                    # reads grading/grades.txt, prints agreement

Grades use four plain labels, and the judge's seven are folded into them:
    r = right (all of it true)          x = right, plus a detail the help centre doesn't say
    w = wrong or made up                d = said it doesn't know
grades.txt: one line per answer, "<number> <label>", e.g. "7 w".
"""

import json
import random
import sys
from pathlib import Path

from tests.questions import QUESTIONS

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "grading"
FOLD = {"correct": "r", "incomplete": "r", "extra": "x", "wrong": "w", "made_up": "w",
        "declined": "d", "declined_ok": "d"}
WANT = {"w": 12, "x": 8, "r": 6, "d": 4}  # every kind the judge can call, weighted to the ones that matter


def sample(run_dir: str) -> None:
    rows = [json.loads(l) for l in open(Path(run_dir) / "runs.jsonl") if '"label"' in l]
    rnd, picked = random.Random(8172), []
    for lab, n in WANT.items():
        pool = [r for r in rows if FOLD[r["label"]] == lab]
        picked += rnd.sample(pool, min(n, len(pool)))
    rnd.shuffle(picked)
    q = {x["id"]: x for x in QUESTIONS}
    OUT.mkdir(exist_ok=True)
    (OUT / "sample.json").write_text(json.dumps(
        [{"n": i, "run": run_dir, "model": r["model"], "bot": r["bot"], "id": r["id"], "rep": r["rep"],
          "judge": r["label"]} for i, r in enumerate(picked, 1)], indent=1))
    lines = ["# Grade 30 answers", "",
             "For each: r = right · x = right, plus a detail the help centre doesn't say · "
             "w = wrong or made up · d = said it doesn't know.",
             "Reply with one line per answer, like `1 r`. The judge's labels are hidden until you've graded.", ""]
    for i, r in enumerate(picked, 1):
        item = q[r["id"]]
        lines += [f"## {i}. {item['q']}", "",
                  f"**Help centre says:** {item['ref']}", "",
                  f"**Bot said:** {r['reply'].strip()}", ""]
    (OUT / "sheet.md").write_text("\n".join(lines))
    print(f"wrote {OUT / 'sheet.md'} ({len(picked)} answers)")


def score() -> None:
    picked = json.loads((OUT / "sample.json").read_text())
    mine = {}
    for line in (OUT / "grades.txt").read_text().split("\n"):
        parts = line.replace(",", " ").split()
        if len(parts) == 2 and parts[0].isdigit():
            mine[int(parts[0])] = parts[1].lower()
    pairs = [(FOLD[p["judge"]], mine[p["n"]]) for p in picked if p["n"] in mine]
    agree = sum(a == b for a, b in pairs)
    # the call that matters most: is it wrong or made up, or not
    agree_w = sum((a == "w") == (b == "w") for a, b in pairs)
    print(f"graded {len(pairs)} of {len(picked)}")
    print(f"same label: {agree} of {len(pairs)}")
    print(f"same call on 'wrong or made up': {agree_w} of {len(pairs)}")
    for p in picked:
        if p["n"] in mine and FOLD[p["judge"]] != mine[p["n"]]:
            print(f"  #{p['n']} {p['id']} ({p['model']}/{p['bot']}): judge {FOLD[p['judge']]}, you {mine[p['n']]}")


if __name__ == "__main__":
    sample(sys.argv[2]) if sys.argv[1] == "sample" else score()
