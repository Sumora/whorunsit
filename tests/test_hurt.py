"""A page that was built to hurt costs seconds and never minutes."""
import time

import pytest

from whorunsit import core, evidence, registers
from whorunsit.reading import Reading
from whorunsit.web import Page


@pytest.mark.parametrize("piece", ["<div>", "<script>", "<a x=\"'>", "CEO ", "Ann ", "<p>Ann Lee</p><p>CEO</p>", "CEO: Ann, ", "- ", "| ", "Dr. ", "A.", "Ann-", "0 ", "(", "retired ", "<a href='/team/ann-lee'>Ann Lee</a>", "\"", "\\", "[", "1234 ", "@", "İ"])
def test_a_page_built_to_hurt(piece):
    began = time.process_time()
    for text in (piece * (300_000 // len(piece)), "<p>Ann Lee CEO</p>" * 20 + "<script>" + piece * (150_000 // len(piece)) + "</script>", "<script type='application/ld+json'>" + piece * (150_000 // len(piece))):
        reading = Reading(Page("https://acme.no/", 200, text), lambda url: Page(url, 404, "", "not found"))
        evidence.best(reading.found)
        reading.identity()
        core.from_rules("acme.no", "Acme AS", reading)
        registers.officers("acme.no", "Acme AS", reading.sheets, lambda address: None)
    assert time.process_time() - began < 12
