"""How a blind test is counted."""
import hashlib
import json
import pathlib
import subprocess
import sys

import pytest

BENCH = pathlib.Path(__file__).parent.parent / "bench"
sys.path.insert(0, str(BENCH))
score = pytest.importorskip("score")

YES, NO, CANNOT = ({"answer": answer, "theirs": True} for answer in ("yes", "no", "cannot"))


@pytest.mark.parametrize("first, second, third, what", [
    (YES, YES, None, "right"), (NO, NO, None, "wrong"), (YES, NO, None, "open"), (YES, NO, YES, "right"), (YES, NO, CANNOT, "wrong"), (CANNOT, CANNOT, None, "open"), (CANNOT, CANNOT, YES, "right"),
    ({**YES, "theirs": False}, {**YES, "theirs": False}, None, "wrong"), ({**YES, "theirs": False}, YES, None, "right"),
])
def test_who_decides(first, second, third, what):
    assert score.verdict(first, second, third) == what


def test_the_range():
    low, high = score.wilson(93, 104)
    assert (round(100 * low), round(100 * high)) == (82, 94)


def test_from_a_table_to_a_number(tmp_path):
    (tmp_path / "a.csv").write_text("website,company,name,level\nacme.com,Acme,Ann Lee,sure\nglobex.com,Globex,Bo Ray,sure\nnobody.com,N,,nobody\n", encoding="utf-8")
    run = lambda *given: subprocess.run([sys.executable, str(BENCH / "score.py"), *given], capture_output=True, text=True, check=True, cwd=tmp_path).stdout
    asked = [json.loads(line) for line in run("shuffle", "a.csv").splitlines()]
    assert {one["website"] for one in asked} == {"acme.com", "globex.com"} and all("level" not in one for one in asked)
    for name in ("r1", "r2"):
        (tmp_path / name).write_text("".join(json.dumps({"q": one["q"], "answer": "yes" if one["website"] == "acme.com" else "no", "theirs": True}) + "\n" for one in asked), encoding="utf-8")
    assert run("count", "a.csv", "r1", "r2").startswith("sure: 1 right of 2 = 50.0 of 100")


def test_the_published_tables_have_no_column_for_a_name():
    """And a website that is a person's full name stands there as a fingerprint, in every table."""
    clear, hashed = set(), set()
    for file in (*BENCH.glob("test*.csv"), BENCH / "open200.csv", BENCH / "thrown_out.csv"):
        head, *rows = file.read_text(encoding="utf-8").splitlines()
        assert head == ("website,reason" if file.stem == "thrown_out" else "website,country,list,size,somebody says who runs it,where" if file.stem == "open200" else "website,country,list,size,read,level,result"), file.name
        for row in rows:
            website = row.partition(",")[0]
            (hashed if website.startswith("sha256:") else clear).add(website)
    assert len(hashed) >= 55 and all(len(one) == 23 for one in hashed)
    assert not hashed & {"sha256:" + hashlib.sha256(one.encode()).hexdigest()[:16] for one in clear}
