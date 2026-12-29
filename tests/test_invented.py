"""Many websites at once, without a model. Who changes a rule looks at both numbers: somebody wrong is worse than nobody."""
from collections import Counter

from invented import website
from made_up import Website

from whorunsit import names
from whorunsit.find import whorunsit


def results(seeds):
    count = Counter()
    for seed in seeds:
        address, front, pages, chief = website(seed)
        found = whorunsit(address, reader=Website(front, at=f"https://{address}/", **{name.replace("-", "_"): page for name, page in pages.items()}), model=None, register=False)
        count["right" if names.same(found.name, chief) else "wrong" if found else "nobody"] += 1
    return count


def test_six_hundred_websites_that_never_were():
    """0.1.0 was right on 76 of 100 of them and wrong on 9."""
    count = results(range(600))
    assert count["right"] >= 540 and count["wrong"] <= 21, count
