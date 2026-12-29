"""Official registers, as they answer. Every number and person is invented; the numbers have a right check digit."""
import dataclasses
import io
import urllib.request

import pytest

from whorunsit import registers
from whorunsit.lines import read

NUMBER = next(f"{n:09}" for n in range(923456780, 923456900) if registers._is_norwegian(f"{n:09}"))
BRREG = registers._BRREG


def sheets(*lines, kind="contact"):
    return [(kind, "https://acme.no/kontakt", read("".join(f"<p>{line}</p>" for line in lines)))]


def role(code, first, last, **more):
    return {"type": {"kode": code}, "person": {"navn": {"fornavn": first, "etternavn": last}, "fodselsdato": "1970-01-01", "erDoed": False}, "avregistrert": False, **more}


def norway(*roles, company="ACME AS"):
    answers = {f"{BRREG}/{NUMBER}/roller": {"rollegrupper": [{"roller": list(roles)}]}, f"{BRREG}/{NUMBER}": {"navn": company}}
    return answers.get


def test_a_company_is_found_by_the_number_on_its_website():
    some = registers.officers("acme.no", "Acme AS", sheets(f"Org.nr. {NUMBER[:3]} {NUMBER[3:6]} {NUMBER[6:]}"), norway(role("LEDE", "Bo", "Ray"), role("DAGL", "Ann", "Lee"), role("DAGL", "Eva", "Holm", avregistrert=True)))
    assert [(one.name, one.job, one.chief) for one in some] == [("Ann Lee", "Daglig leder", True), ("Bo Ray", "Styrets leder", False)]
    assert "1970" not in repr(some)                             # a birth date goes nowhere


@pytest.mark.parametrize("line", ["Org.nr. 923 456 78", "Tlf. 22 33 44 55", f"Org.nr. {int(NUMBER) + 1}"])
def test_no_number_no_question(line):
    asked = []
    assert registers.officers("acme.no", "", sheets(line), lambda address: asked.append(address)) == [] and not asked


def test_a_group_that_lists_its_companies_is_left_alone():
    many = [f"Org.nr. {n}" for n in range(923456780, 923456900) if registers._is_norwegian(str(n))][:5]
    assert registers.officers("acme.no", "", sheets(*many), norway(role("DAGL", "Ann", "Lee"))) == []


def test_a_sole_trader_is_a_private_person():
    assert registers.officers("acme.no", "", sheets(f"Org.nr. {NUMBER}"), norway(role("INNH", "Ann", "Lee"))) == []


@pytest.mark.parametrize("change, names", [({}, ["Ann Lee"]), ({"statut_diffusion": "P"}, []), ({"etat_administratif": "C"}, []), ({"opposition_diffusion_commerciale": True}, []), ({"nature_juridique": "1000"}, [])])
def test_in_france_whoever_objects_is_left_out(change, names):
    siren = next(str(n) for n in range(552081300, 552081400) if registers._is_french(str(n)))
    row = {"siren": siren, "etat_administratif": "A", "statut_diffusion": "O", "opposition_diffusion_commerciale": False, "nature_juridique": "5710", "nom_raison_sociale": "ACME",
           "dirigeants": [{"type_dirigeant": "personne physique", "nom": "LEE", "prenoms": "ANN MARIE", "qualite": "Président de SAS", "date_de_naissance": "1970-01"}]}
    some = registers.officers("acme.fr", "Acme", sheets(f"RCS Paris {siren}"), lambda address: {"results": [{**row, **change}]})
    assert [one.name for one in some] == names and "1970" not in repr(some)


def test_who_checks_the_books_runs_nothing():
    siren = next(str(n) for n in range(552081300, 552081400) if registers._is_french(str(n)))
    row = {"siren": siren, "etat_administratif": "A", "statut_diffusion": "O", "opposition_diffusion_commerciale": False, "nature_juridique": "5710", "nom_raison_sociale": "ACME",
           "dirigeants": [{"type_dirigeant": "personne physique", "nom": "RAY", "prenoms": "BO", "qualite": f"Commissaire aux comptes {what}"} for what in ("titulaire", "suppléant")]}
    assert registers.officers("acme.fr", "Acme", sheets(f"RCS Paris {siren}"), lambda address: {"results": [row]}) == []


def test_whose_register_entry_it_is():
    ann = registers.Officer("Ann Lee", "Gérant", True, "R", "https://register.example", "ACME HOLDING")
    assert registers.is_theirs(ann, ["Acme"]) and not registers.is_theirs(ann, ["Globex"]) and registers.is_theirs(ann, ["Globex", "acme"])
    assert not registers.is_theirs(ann, []) and not registers.is_theirs(ann, ["", "AS", "H"])


def test_every_register_says_what_allows_us_to_ask():
    for one in registers.REGISTERS.values():
        assert one.allows and one.terms.startswith("https://")


def test_the_british_one_needs_a_key():
    assert registers.fetch("https://api.company-information.service.gov.uk/company/01234567") is None


@pytest.fixture
def clock(monkeypatch):
    """No register is asked and nobody waits: the pauses are written down."""
    waits = []
    monkeypatch.setattr(registers, "time", type("Clock", (), {"monotonic": staticmethod(lambda: 1000.0), "sleep": staticmethod(waits.append)}))
    monkeypatch.setattr(registers, "_LAST", {})
    monkeypatch.setattr(registers, "_TOLD", set())
    return waits


def test_the_british_key_stays_with_the_british(monkeypatch, clock):
    """Python takes the headers of a question along wherever an answer sends it on."""
    asked = []
    monkeypatch.setenv("COMPANIES_HOUSE_KEY", "no-key")
    monkeypatch.setattr(registers.urllib.request, "urlopen", lambda request, **_: asked.append(request) or io.BytesIO(b"{}"))
    assert registers.fetch("https://api.company-information.service.gov.uk/company/01234567") == {}
    assert asked[0].get_header("Authorization").startswith("Basic ")
    onward = urllib.request.HTTPRedirectHandler().redirect_request(asked[0], None, 302, "Found", {}, "https://globex.example/")
    assert not onward.has_header("Authorization") and onward.has_header("User-agent")


def test_a_long_queue_at_a_register_is_spoken_of_once(monkeypatch, clock, caplog):
    monkeypatch.setattr(registers.urllib.request, "urlopen", lambda *_, **__: io.BytesIO(b"{}"))
    for _ in range(8):
        registers.fetch(BRREG)
    assert clock == [0, 10, 20, 30, 40, 50, 60, 70]
    assert [record.getMessage() for record in caplog.records] == ["the register data.brreg.no wants 10 seconds between two questions, and 4 are waiting; without it (--no-register) nobody waits"]


@pytest.mark.parametrize("website, country, whose", [("https://acme.no/", "", "Norway's"), ("acme.no", "", "Norway's"), ("https://acme.com/", "Norway", "Norway's"), ("https://acme.no/", "France", ""), ("https://acme.com/", "", ""),
                                                     ("https://acme.fr/", "", ""), ("ann lee", "", ""), ("", "", "")])
def test_whose_register_is_a_slow_one(website, country, whose):
    assert registers.slow(website, country) == whose


@pytest.mark.parametrize("website, country, asked", [("acme.co.uk", "", True), ("acme.co.uk", "United Kingdom", True), ("acme.com", "UK", True), ("acme.com", "Latvia", False), ("acme.com", "", False)])
def test_a_british_company_without_a_number_is_looked_for_by_its_name(website, country, asked, monkeypatch):
    seen = []
    british = registers.REGISTERS["gb"]
    monkeypatch.setitem(registers.REGISTERS, "gb", dataclasses.replace(british, find=lambda *a: seen.append(a[1]) or ""))
    monkeypatch.setitem(registers.REGISTERS, "lv", dataclasses.replace(registers.REGISTERS["lv"], find=lambda *a: ""))
    assert registers.officers(website, "Acme Ltd", sheets("We build pumps."), lambda address: None, country) == [] and bool(seen) == asked
