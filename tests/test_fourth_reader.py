"""What a fourth reader found in the cures of the third reader's findings: ordinary pages that were right and "sure" before them, and less after. Every person, company and page is invented."""
import re

import pytest
from made_up import Says, Website, cards, links

from whorunsit import ask, proof, registers
from whorunsit.find import whorunsit
from whorunsit.words import fold

DANA, KIM = ("Dana Cole", "Head of Sales"), ("Kim Fox", "Office Manager")


class Honest(Says):
    """The excerpt that holds the name and the job."""

    def ask(self, system, user):
        if system in (ask.LAST, ask.DOUBT):
            return super().ask(system, user)
        some = [fold(row) for row in user.splitlines() if re.match(r"\d+ \(", row)]
        return "\n".join(f"{next((at for at, row in enumerate(some, 1) if fold(name.split()[0]) in row and fold(job) in row), 1)};{name};{job};{kind}" for name, job, kind in self.picks)


def answer(name, job, site="acme.com", front="", title="Acme", **pages):
    web = Website(front + links(*pages), at=f"https://{site}/", title=title, **pages)
    return whorunsit(site, None, reader=web, model=Honest((name, job, "TOP")), register=False)


def sure(name, job, line, site="acme.com", **more):
    found = answer(name, job, site, about="".join(f"<p>{one}</p>" for one in line.split(" / ")), **more)
    return (found.name, found.level) == (name, "sure")


# HIGH. Right and "sure" in 0.1.0 and before the last cures.

@pytest.mark.parametrize("name, job, line, site", [
    ("Ann Lee", "owner", "Ann Lee is the owner of the company.", "acme.com"), ("Ann Lee", "President and CEO", "Ann Lee is the President and CEO of the company.", "acme.com"), ("Ann Lee", "president", "Ann Lee is president of our company.", "acme.com"),
    ("Ann Lee", "President", "Ann Lee, President of the Company", "acme.com"), ("Ann Lee", "Geschäftsführerin", "Geschäftsführerin der GmbH: Ann Lee", "acme.de"), ("Ann Lee", "Geschäftsführerin", "Ann Lee ist Geschäftsführerin der GmbH.", "acme.de"),
    ("Ann Lee", "Présidente", "Présidente de la SAS : Ann Lee", "acme.fr"), ("Ann Lee", "gérante", "Ann Lee, gérante de la SARL Acme", "acme.fr"), ("Ana García", "Administradora única", "Administradora única de la S.L.: Ana García", "acme.es")])
def test_the_company_is_this_one(name, job, line, site):
    """"the page says more: owner of the company": the word "company", "GmbH", "SAS" alone is taken for the name of another company"""
    assert sure(name, job, line, site)


@pytest.mark.parametrize("job, line, site", [
    ("CEO", "Ann Lee, Founder & CEO, Bo Ray, CTO", "acme.com"), ("CEO", "Ann Lee is the founder and CEO, Bo Ray is the CTO.", "acme.com"), ("CEO", "Ann Lee - Founder & CEO - Bo Ray - CTO", "acme.com"), ("Owner", "Ann Lee, Chef and Owner, Bo Lee, Front of House", "acme.com"),
    ("Geschäftsführerin", "Ann Lee, Gründerin und Geschäftsführerin, Bo Ray, Technik", "acme.de"), ("gérante", "Ann Lee, fondatrice et gérante, Bo Ray, chef d'atelier", "acme.fr"), ("eigenaar", "Ann Lee, oprichter en eigenaar, Bo Ray, verkoop", "acme.nl")])
def test_the_next_person_in_the_line(job, line, site):
    """a comma or a dash behind the job is enough to give it to whoever comes next"""
    assert sure("Ann Lee", job, line, site)


@pytest.mark.parametrize("job, text", [("Owner", "Ann bought the shop from its former owner Bo Ray in 2012."), ("Managing Director", "In 2015 she took over from Managing Director Bo Ray."), ("CEO", "Ann succeeded our first CEO, Bo Ray, in 2019."),
                                       ("Managing Director", "Ann runs Acme together with Managing Director Bo Ray.")])
def test_her_card_speaks_of_the_one_before(job, text):
    assert answer("Ann Lee", job, team=cards(("Ann Lee", job, text), DANA)).level == "sure"


def test_a_customer_has_an_owner_too():
    """the words of a customer below her card take her "sure" away"""
    assert answer("Ann Lee", "Owner", team=cards(("Ann Lee", "Owner"), ("“They fixed our roof in a day.”", "Bo Ray, Owner, Globex Bakery"))).level == "sure"
    assert answer("Ann Lee", "President", team=cards(("Ann Lee", "President, Martin Electric"), DANA), title="Martin Electric").level == "sure"


@pytest.mark.parametrize("line, job", [("Ann Lee (Managing Director & Company Secretary)", "Managing Director"), ("Ann Lee (Owner/Office Manager)", "Owner"), ("Ann Lee (CEO, mentor)", "CEO"), ("Ann Lee / (Owner & Office Manager)", "Owner")])
def test_two_jobs_in_brackets(line, job):
    """nobody: the title is cut at its first bracket, and nothing is left"""
    assert answer("Ann Lee", job, team=cards(tuple(line.split(" / ")), DANA)).level == "sure"


@pytest.mark.parametrize("name, job, line, site", [
    ("Ann Lee", "Inhaberin", "Ann Lee war von 1998 bis 2010 Mitinhaberin, seit 2010 ist sie alleinige Inhaberin.", "acme.de"), ("Ann Lee", "Inhaberin", "Ann Lee, Inhaberin / Ann Lee war von 2005 bis 2012 Partnerin, dann gründete sie die eigene Kanzlei.", "acme.de"),
    ("Ann Lee", "daglig leder", "Ann Lee, daglig leder / Ann Lee var fra 2005 til 2012 daglig leder og partner i Globex AS.", "acme.no"), ("Ann Lee", "gérante", "Ann Lee, gérante / Ann Lee était de 2005 à 2012 directrice générale et associée de Globex.", "acme.fr"),
    ("Ana García", "Directora General", "Ana García, Directora General / Ana García fue de 2005 a 2012 directora general y socia de Globex.", "acme.es")])
def test_a_post_before_this_one_is_no_farewell(name, job, line, site):
    """nobody: "war von 2005 bis 2012 Geschäftsführerin und ..." is read up to the "und\""""
    assert sure(name, job, line, site)


@pytest.mark.parametrize("line, front", [("Ann Lee is the managing director of Globex Pumps Ltd.", "<footer>Acme is a trading name of Globex Pumps Ltd</footer>"), ("Éditeur : Globex Bois SARL, 12 rue des Roses / Managing director de Globex Bois SARL : Ann Lee", "")])
def test_our_own_legal_name(line, front):
    """Acme is the brand, and Globex Pumps Ltd its company"""
    assert sure("Ann Lee", "managing director", line, front=front)


# HIGH. Right and "sure" in 0.1.0 only: lost in the first round of cures, and nobody has seen it.

@pytest.mark.parametrize("name, job, line, site", [("Anna Berg", "VD", "Anna Berg, VD på Acme", "acme.se"), ("Anna Berg", "VD", "Anna Berg är VD på Acme AB.", "acme.se"), ("Kari Hansen", "daglig leder", "Kari Hansen er daglig leder på Acme Hotell.", "acme.no"),
                                                   ("Hans Jensen", "direktør", "Hans Jensen, direktør på Acme", "acme.dk")])
def test_at_is_no_personal_assistant(name, job, line, site):
    """nobody: "på" is read as "PA\""""
    assert sure(name, job, line, site)


@pytest.mark.parametrize("name, job, line, site", [
    ("Mario Rossi", "titolari", "Mario e Anna Rossi, titolari", "acme.it"), ("Juan García", "propietarios", "Juan y Ana García, propietarios", "acme.es"), ("João Silva", "proprietários", "João e Ana Silva, proprietários", "acme.pt"),            # one person made of two, "sure"
    ("Jan de Vries", "Eigenaren", "Eigenaren Jan en Anna de Vries heten u welkom.", "acme.nl"), ("Hans von Berg", "Inhaber", "Hans und Anna von Berg, Inhaber", "acme.de"), ("Ann Lee", "Owners", "Dr. Ann and Dr. Bo Lee, Owners", "acme.com"),    # nobody
    ("Ann Lee", "Inhaber", "Ann u. Bo Lee, Inhaber", "acme.de"), ("Peter Lee", "owners", "Peter and Mary Ann Lee, owners", "acme.com")])
def test_a_couple(name, job, line, site):
    assert sure(name, job, line, site)


@pytest.mark.parametrize("name, job, line, site", [("Ann Lee", "Owners", "Ann Lee & Bo Ray – Owners", "acme.com"), ("Ann Lee", "Geschäftsführer", "Ann Lee und Bo Ray – Geschäftsführer", "acme.de"), ("Ann Lee", "owners", "Ann Lee and her husband Bo Lee, owners of Acme, live next door.", "acme.com"),
                                                   ("Ann Lee", "Inhaber", "Ann Lee und ihr Mann Bo Lee, Inhaber", "acme.de"), ("Ana García", "propietarios", "Ana García y su marido Pedro Ruiz, propietarios", "acme.es")])
def test_one_job_for_both(name, job, line, site):
    """"the page may give this job to somebody else": a dash before the job, or "her husband" between the names"""
    assert sure(name, job, line, site)


@pytest.mark.parametrize("line", ["Ann Lee - Bo Ray, CEO", "Ann Lee and our founder and CEO, Bo Ray, opened the hall.", "Ann Lee, Sales Manager, CEO Bo Ray", "Ann Lee, daughter of founder and CEO Bo Lee", "Ann Lee – Office – CEO – Bo Ray", "Photo: Ann Lee. Founder and CEO, Bo Ray"])
def test_the_cures_for_these_open_nothing(line):
    """passes before and after: what the last cures were for"""
    assert not sure("Ann Lee", "CEO", line)


@pytest.mark.parametrize("title, site", [("Gérant du restaurant", "acme.fr"), ("Gérant de l'agence", "acme.fr"), ("Managing Director of the clinic", "acme.com"), ("CEO of the practice", "acme.com"), ("President of the store", "acme.com")])
def test_the_restaurant_is_the_house_itself(title, site):
    """likely also when the title is copied whole"""
    assert answer("Ann Lee", title, site, team=cards(("Ann Lee", title), KIM)).level == "sure"


# HIGH. Wrong and "sure".

@pytest.mark.parametrize("title, job", [("Managing Director of the Boston clinic", "Managing Director"), ("CEO of the Globex clinic", "CEO")])
def test_one_clinic_of_several(title, job):
    """"likely" before the last cures: "of the" and one unknown word is now the house itself, whatever follows"""
    assert answer("Ann Lee", job, team=cards(("Ann Lee", title), ("Bo Ray", "CEO"))).level == "likely"


@pytest.mark.parametrize("line, job", [("Bo Ray, Founder & CEO, Ann Lee, CTO", "CEO"), ("Bo Ray is the founder and CEO, Ann Lee is the CTO.", "CEO"), ("Bo Ray, Gründer und Geschäftsführer, Ann Lee, Technik", "Geschäftsführer")])
def test_the_second_job_of_the_one_before(line, job):
    """a careless model, all versions"""
    assert not sure("Ann Lee", job, line)


# HIGH. The registers.

CZ = next(str(n) for n in range(27081300, 27081400) if registers._is_czech(str(n)))
NO, FR = "974 760 673", "552 081 317"


def _of_the_register(monkeypatch, land, called, *lines):
    entry = {"no": {"navn": called}, "fr": {"results": [{"siren": "552081317", "etat_administratif": "A", "statut_diffusion": "O", "opposition_diffusion_commerciale": False, "nature_juridique": "5710", "nom_raison_sociale": called,
                                                         "dirigeants": [{"type_dirigeant": "personne physique", "nom": "LEE", "prenoms": "ANN", "qualite": "Président de SAS"}]}]},
             "cz": {"zaznamy": [{"obchodniJmeno": [{"hodnota": called}], "statutarniOrgany": [{"nazevOrganu": "Jednatelé", "clenoveOrganu": [{"fyzickaOsoba": {"jmeno": "ANN", "prijmeni": "LEE"}, "nazevAngazma": "jednatel"}]}]}]}}[land]
    monkeypatch.setattr(registers, "fetch", lambda address: {"rollegrupper": [{"roller": [{"type": {"kode": "DAGL"}, "person": {"navn": {"fornavn": "Ann", "etternavn": "Lee"}}}]}]} if address.endswith("/roller") else entry)
    web = Website("<p>Welcome</p>" + "".join(f"<p>{line}</p>" for line in lines), at=f"https://acme.{land}/")
    return whorunsit(f"acme.{land}", None, reader=web, model=None, register=True)


@pytest.mark.parametrize("land, called, lines", [
    ("cz", "Nordic Pumpy s.r.o.", (f"Nordic Pumpy s.r.o., IČO: {CZ}, DIČ: CZ{CZ}",)), ("cz", "Nordic Pumpy s.r.o.", (f"© 2026 Nordic Pumpy s.r.o. | IČO: {CZ}",)), ("cz", "Nordic Pumpy s.r.o.", ("Nordic Pumpy s.r.o.", "Růžová 1", "110 00 Praha 1", f"IČO: {CZ}")),
    ("cz", "Nordic Pumpy s.r.o.", (f"Provozovatel: Nordic Pumpy s.r.o., IČO: {CZ}",)), ("fr", "NORDIC POMPES", (f"Nordic Pompes SAS au capital de 10 000 € - RCS Paris {FR}",)), ("fr", "LA MAISON DU PAIN", (f"La Maison du Pain SARL, RCS Paris {FR}",)),
    ("fr", "NORDIC POMPES", (f"Éditeur du site : Nordic Pompes, SAS au capital de 10 000 euros, RCS Paris {FR}",)), ("no", "BYGG OG VARME AS", (f"Bygg og varme AS, org.nr. {NO}",)), ("no", "PUMPER PÅ HJUL AS", (f"Pumper på Hjul AS, org.nr. {NO}",)),
    ("no", "NORDIC PUMPS AS", (f"Selger er Nordic Pumps AS, Storgata 1, 0155 Oslo, post@acme.no, 22 33 44 55, organisasjonsnummer {NO}, og betegnes i det følgende som selger.",)), ("no", "NORDIC PUMPS AS", ("Firmanavn: Nordic Pumps AS", f"Org.nr.: {NO}"))])
def test_its_own_number_on_an_ordinary_page(monkeypatch, land, called, lines):
    """"the register speaks of another company": "s.r.o." begins with a small letter, and so do "au capital" and "på\""""
    found = _of_the_register(monkeypatch, land, called, *lines)
    assert (found.name, found.level) == ("Ann Lee", "sure")


@pytest.mark.parametrize("land, lines", [("no", ("Nettside levert av", "Globex AS", f"Org.nr. {NO}")), ("no", ("Vår leverandør", "Globex AS", "Storgata 1", f"Org.nr. {NO}")), ("no", ("Våre kunder", f"Globex AS (org.nr. {NO})")), ("fr", ("Conception et réalisation", "Globex SAS", f"SIRET {FR} 00017")),
                                         ("fr", ("Crédits photos", "Globex SAS", f"SIRET {FR} 00017")), ("fr", ("Médiateur de la consommation", f"Globex SAS, SIRET {FR} 00017"))])
def test_the_number_of_somebody_else_below_a_heading(monkeypatch, land, lines):
    assert _of_the_register(monkeypatch, land, "GLOBEX", *lines).level != "sure"


# LOW.

@pytest.mark.parametrize("line, job, words", [("Avdelning 3: Ann Lee, VD", "vd", "Ann Lee, VD"), ("Homeowners 24/7 hotline: Ann Lee, Owner", "owner", "Ann Lee, Owner"), ("Geschäftsführer gemäß § 35 GmbHG: Ann Lee", "geschaftsfuhrer", "Geschäftsführer gemäß § 35 GmbHG: Ann Lee")])
def test_a_proof_is_not_cut_in_a_word(line, job, words):
    """'Avd ... Ann Lee, VD'"""
    said = proof.without_private(line, ["ann lee", job])
    assert words in said and not re.search(r"\w \.\.\. ", said.replace(words, ""))


def test_a_town_above_the_first_name_is_no_job():
    """Names above their jobs, under the name of a town, and the excerpt ends with a name: seen on a real page of 40 people."""
    staff = [("Ann Lee", "Managing Director"), ("Bo Ray", "Deputy Managing Director & Head of Conservation"), ("Dana Cole", "Finance Manager"), ("Kim Fox", "Associate Director"), ("Eva Brandt", "Senior Archaeologist"), ("Max Holm", "Project Manager"), ("Ida Cole", "Surveyor")]
    found = answer("Ann Lee", "Managing Director", team="<h2>Edinburgh</h2>" + "".join(f"<p>{line}</p>" for person in staff for line in person))
    assert (found.name, found.level) == ("Ann Lee", "sure")
