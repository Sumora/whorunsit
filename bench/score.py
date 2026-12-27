"""Count a blind test. Python 3.10, nothing else.

    python3 score.py shuffle answers.csv > questions.jsonl          the tool's names in a random order, for the readers
    python3 score.py count answers.csv R1.jsonl R2.jsonl [R3.jsonl]

`answers.csv` is what `whorunsit --csv` writes, or any table with the columns website, name and level (sure, likely, nobody). A
reader's file has one line for a question: {"q": 1, "answer": "yes|no|cannot", "theirs": true}. "theirs": is the website this company's?
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import math
import pathlib
import sys


def questions(path: str) -> list[dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["name"]]
    return sorted(rows, key=lambda row: hashlib.sha256(f"shuffle|{row['website']}|{row['name']}".encode()).hexdigest())


def verdict(first: dict, second: dict, third: dict | None) -> str:
    """right, wrong, or open while a third look is missing. The rule in words is in READERS.md."""
    if not first.get("theirs", True) and not second.get("theirs", True):
        return "wrong"
    if first["answer"] == second["answer"] != "cannot":
        return "right" if first["answer"] == "yes" else "wrong"
    return "open" if third is None else "right" if third["answer"] == "yes" else "wrong"


def wilson(right: int, of: int, z: float = 1.96) -> tuple[float, float]:
    """Between which shares the truth lies, 95 times of 100."""
    share = right / of
    middle, half = (share + z * z / 2 / of) / (1 + z * z / of), z * math.sqrt(share * (1 - share) / of + z * z / 4 / of / of) / (1 + z * z / of)
    return middle - half, middle + half


def count(path: str, *files: str) -> None:
    readers = [{one["q"]: one for one in map(json.loads, pathlib.Path(file).read_text(encoding="utf-8").splitlines())} for file in files]
    first, second, third = readers[0], readers[1], readers[2] if len(readers) > 2 else {}
    counted: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    for number, row in enumerate(questions(path), 1):
        counted[row["level"]][verdict(first[number], second[number], third.get(number))] += 1
    for level, found in counted.items():
        of = found["right"] + found["wrong"] + found["open"]
        low, high = wilson(found["right"], of)
        print(f"{level}: {found['right']} right of {of} = {100 * found['right'] / of:.1f} of 100 (between {100 * low:.0f} and {100 * high:.0f}); {found['wrong']} wrong, {found['open']} open")


if __name__ == "__main__":
    if sys.argv[1:2] == ["shuffle"] and len(sys.argv) == 3:
        for at, one in enumerate(questions(sys.argv[2]), 1):
            print(json.dumps({"q": at, "company": one.get("company", ""), "website": one["website"], "name": one["name"]}, ensure_ascii=False))
    elif sys.argv[1:2] == ["count"] and len(sys.argv) in (5, 6):
        count(*sys.argv[2:])
    else:
        sys.exit(__doc__)
