"""Company websites that never were, each with a known answer. `website(seed)` mixes at random what real ones have: ten languages, ten layouts, the crew in any order, a line about somebody's life, customers who
speak, a board with the chiefs of other companies, daughters, a former chief, a legal page. Whoever changes a rule sees here what else it moves: a reader finds what he thinks of, this finds the rest."""
import random

FIRST = "Ann Bo Dana Kim Tim Laura Peter Maria Thomas Julia Jörg Sofia Marek Zuzana Piotr Agnieszka Lars Ingrid Pekka Janne Giulia Marco Carmen Javier Chloé François João Beatriz Zoltán Katalin Ivan Olena Mehmet Elif".split()
RARE = "Guoqing Xiaoping Weiping Hansueli Siren Torbjørg Ngozichukwu Ermenegilda Santtu Daumantas Kwabena Oddbjørn Thaddäa Jaroslavna Phuwadon Iñigo-Mari Lwazi Tsvetelina Ásdísrún Meiramgul".split()        # on no list of ours
LAST = "Lee Ray Cole Fox Roe Zhang Wu Näf Berg Hansen Koskinen Novak Kowalski Rossi García Lefevre Moreau Silva Santos Nagy Horvat Petrov Demir Okafor Mensah Virtanen Lindqvist Dvořák O'Neill McKay Baker Young Stone Brandt Köhler Weiß".split()
HOUSES = ["Globex", "Initech Pumps", "Umbra Foods", "Nordwind", "Hanse Logistik", "Vento", "Blue Harbour", "Kestrel", "Solaria", "Tecnoval"]
FORMS = ["Ltd", "GmbH", "AG", "S.r.l.", "s.r.o.", "a.s.", "Sp. z o.o.", "AB", "AS", "Oy", "B.V.", "b.v.", "SAS", "S.L.", "Inc.", "LLC", "Kft.", "d.o.o."]
KINDS = [*FORMS, "e.V.", "Group", "Bank", "Studio", "Hotel", "Clinic", "group", "software"]
#: A post of which a company has one.
CHIEFS = {"CEO", "Founder & CEO", "President and CEO", "Chief Executive Officer", "Co-Founder & CEO", "PDG", "Directrice générale", "Director general", "Directora general", "Amministratore delegato", "Direttore generale", "VD", "Verkställande direktör",
          "Grundare och VD", "Daglig leder", "Administrerende direktør", "Gründer og daglig leder", "Prezes Zarządu", "Dyrektor Generalny", "Algemeen directeur", "Generální ředitel"}

#: For each language: who runs it, who works there, the heading over the crew, the legal page and its words before a name, address, team page, page about the company.
LANDS = {
    "en": (["CEO", "Managing Director", "Owner", "Founder & CEO", "Founder and Managing Director", "President and CEO", "Chief Executive Officer", "Owner and Managing Director", "Co-Founder & CEO"],
           ["Sales Manager", "Accountant", "Head of Sales", "Office Manager", "Software Engineer", "CFO", "Marketing Lead"], ["Our Team", "Meet the team", "Leadership", "Management"], "imprint", ["Managing Director:", "Represented by:"], "acme.com", "team", "about-us"),
    "de": (["Geschäftsführer", "Geschäftsführerin", "Inhaber", "Inhaberin", "Gründer & Geschäftsführer", "Geschäftsführender Gesellschafter"], ["Vertriebsleiter", "Buchhaltung", "Prokurist", "Assistentin der Geschäftsführung", "Werkstattleiter", "Auszubildende"],
           ["Unser Team", "Geschäftsführung", "Ansprechpartner"], "impressum", ["Geschäftsführer:", "Vertreten durch:", "Vertreten durch die Geschäftsführerin", "Inhaber:"], "acme.de", "team", "ueber-uns"),
    "fr": (["Gérant", "Gérante", "PDG", "Président", "Directrice générale", "Fondateur et gérant"], ["Responsable commerciale", "Comptable", "Assistante de direction", "Directeur technique"], ["Notre équipe", "Direction"],
           "mentions-legales", ["Gérante :", "Directeur de la publication :", "Représentée par"], "acme.fr", "equipe", "a-propos"),
    "es": (["Director general", "Directora general", "Gerente", "Fundadora y directora", "Propietario", "Administradora única"], ["Responsable de ventas", "Contable", "Recepción", "Jefe de taller"], ["Nuestro equipo", "Equipo directivo"],
           "aviso-legal", ["Titular:", "Representante legal:"], "acme.es", "equipo", "sobre-nosotros"),
    "it": (["Titolare", "Amministratore delegato", "Amministratore unico", "Fondatrice e titolare", "Direttore generale"], ["Responsabile commerciale", "Contabilità", "Segreteria"], ["Il nostro team", "Direzione"],
           "note-legali", ["Legale rappresentante:", "Titolare:"], "acme.it", "team", "chi-siamo"),
    "sv": (["VD", "Verkställande direktör", "Grundare och VD", "Ägare"], ["Säljare", "Ekonomiansvarig", "Projektledare"], ["Medarbetare", "Ledning"], "om-oss", ["VD:"], "acme.se", "medarbetare", "om-oss"),
    "no": (["Daglig leder", "Administrerende direktør", "Gründer og daglig leder"], ["Selger", "Regnskap", "Prosjektleder"], ["Ansatte", "Ledelse"], "om-oss", ["Daglig leder:"], "acme.no", "ansatte", "om-oss"),
    "pl": (["Prezes Zarządu", "Właściciel", "Właścicielka", "Dyrektor Generalny"], ["Kierownik sprzedaży", "Księgowa", "Specjalista"], ["Nasz zespół", "Zarząd"], "o-firmie", ["Prezes Zarządu:", "Reprezentowana przez:"], "acme.pl", "zespol", "o-nas"),
    "nl": (["Directeur", "Algemeen directeur", "Eigenaar", "Oprichter en eigenaar"], ["Verkoop", "Administratie", "Projectleider"], ["Ons team", "Directie"], "colofon", ["Directeur:"], "acme.nl", "team", "over-ons"),
    "cs": (["Jednatel", "Jednatelka", "Majitel", "Generální ředitel"], ["Obchodní zástupce", "Účetní", "Vedoucí výroby"], ["Náš tým", "Vedení"], "o-nas", ["Jednatel:"], "acme.cz", "tym", "o-nas"),
}
LIFE = {"en": ["Builds the software and the agent behind it", "Leads the company since 2010", "Loves dogs and strong coffee.", "Has worked at a bank before", "Joined the group in 2012", "Runs our studio and the shop", "20 years in the hotel business", "Studied at the University of Oslo"],
        "de": ["Leitet das Unternehmen seit 2010", "Leitet die Praxis seit 1999", "Hat zuvor in einer Bank gearbeitet", "Kümmert sich um alles"], "fr": ["Dirige la société depuis 2010", "Passionnée par son métier", "A fondé l'agence avec sa sœur"],
        "es": ["Dirige el estudio desde 2010", "Lleva el hotel con su hermana"], "it": ["Guida l'azienda dal 2010", "Lavora in hotel da vent'anni"], "sv": ["Har drivit hotellet sedan 1999"], "no": ["Har drevet hotellet siden 1999"], "pl": ["Prowadzi hotel od 2010 roku"],
        "nl": ["Leidt het hotel sinds 1999"], "cs": ["Vede hotel od roku 1999"]}
DAUGHTERS = {"en": ["Subsidiaries", "Our companies", "Group companies"], "de": ["Tochtergesellschaften", "Unsere Gesellschaften"], "fr": ["Nos filiales", "Sociétés du groupe"], "es": ["Empresas del grupo"], "it": ["Società del gruppo"], "sv": ["Dotterbolag"], "no": ["Datterselskaper"],
             "pl": ["Spółki zależne"], "nl": ["Dochterondernemingen"], "cs": ["Dceřiné společnosti"]}
CUSTOMERS = {"en": ["What our customers say", "Testimonials", ""], "de": ["Das sagen unsere Kunden", "Referenzen", ""], "fr": ["Témoignages", "Avis clients", ""], "es": ["Testimonios", ""], "it": ["Dicono di noi", ""], "sv": ["Kunder", ""], "no": ["Kunder", ""],
             "pl": ["Opinie klientów", ""], "nl": ["Klanten", ""], "cs": ["Reference", ""]}
BOARDS = {"en": ["Board of Directors", "Our Board"], "de": ["Aufsichtsrat", "Beirat"], "fr": ["Conseil d'administration"], "es": ["Consejo de Administración"], "it": ["Consiglio di Amministrazione"], "sv": ["Styrelsen"], "no": ["Styret"], "pl": ["Rada Nadzorcza"],
          "nl": ["Raad van Commissarissen"], "cs": ["Dozorčí rada"]}
PRAISE = ["They did what they said, and on time.", "We would work with them again any day.", "Fast, friendly and very good at what they do."]


def _lines(*lines):
    return "".join(f"<p>{line}</p>" for line in lines if line)


class _Crew:
    def __init__(self, dice, style):
        self.dice, self.style, self.used, self.dash = dice, style, set(), dice.choice([", ", " – ", " | ", " - "])

    def person(self, rare):
        while True:
            first, last = self.dice.choice(RARE if self.dice.random() < rare else FIRST), self.dice.choice(LAST)
            if not {first, last} & self.used:
                self.used |= {first, last}
                return f"{first} {last}" if self.dice.random() > .08 else f"{first} {self.dice.choice('ABEHKM')}. {last}"

    def house(self):
        return f"{self.dice.choice(HOUSES)} {self.dice.choice(KINDS)}"

    def card(self, name, job, *more):
        return {
            "one line": _lines(f"{name}, {job}", *more), "dash": f"<div>{_lines(f'{name}{self.dash}{job}', *more)}</div>", "heading": f"<h3>{name}</h3>{_lines(job, *more)}", "job first": f"<div>{_lines(job, name, *more)}</div>",
            "table": f"<tr><td>{name}</td><td>{job}</td>{''.join(f'<td>{one}</td>' for one in more)}</tr>", "caps": f"<div>{_lines(name.upper(), job, *more)}</div>", "flat": _lines(name, job, *more), "li": f"<li>{_lines(name, job, *more)}</li>",
        }.get(self.style, f"<div>{_lines(name, job, *more)}</div>")

    def all(self, cards):
        return f"<table>{''.join(cards)}</table>" if self.style == "table" else f"<ul>{''.join(cards)}</ul>" if self.style == "li" else "".join(cards)


def website(seed):
    """`(address, front page, {name: page}, who runs it)`"""
    dice = random.Random(seed)
    land = dice.choice([*LANDS, "en", "en", "de"])
    tops, staff, heads, law, before, address, team, about = LANDS[land]
    crew = _Crew(dice, dice.choice(["div", "div", "li", "flat", "table", "heading", "one line", "job first", "dash", "caps"]))
    chief, top, life = crew.person(.25), dice.choice(tops), dice.random() < .3
    cards = [crew.card(chief, top, dice.choice(LIFE[land]) if life else "")] + [crew.card(crew.person(.12), dice.choice(staff), dice.choice(LIFE[land]) if life and dice.random() < .6 else "") for _ in range(dice.randint(1, 5))]
    if dice.random() < .3:
        dice.shuffle(cards)
    where = dice.choice(["team", "team", "about", "law", "team and law"])
    head = dice.choice([*heads, ""] if where != "about" else heads)
    ours, others = (f"<h1>{head}</h1>" if head else "") + crew.all(cards), []

    if dice.random() < .35:                 # customers who speak
        title, quoted, shape, said = dice.choice(CUSTOMERS[land]), dice.random() < .6, dice.randrange(5), ""
        for _ in range(dice.randint(1, 3)):
            name, job, house = crew.person(.1), dice.choice(tops), crew.house()
            said += (f"<p>“{dice.choice(PRAISE)}”</p>" if quoted else "") + f"<div>{_lines(*[(name, job, house), (name, house, job), (f'{name}, {job}', house), (name, f'{job}, {house}'), (f'{name}, {job}, {house}',)][shape])}</div>"
        others.append((f"<h2>{title}</h2>" if title else "") + said)
    if dice.random() < .2:                  # a board: people with the job they have elsewhere, mostly with their company, and sometimes our own chief
        guests = []
        for _ in range(dice.randint(1, 3)):
            job = dice.choice(["President and CEO", "CEO", "Managing Director", "Founder"] if land == "en" else tops)
            guests.append((crew.person(.1), job) if top in CHIEFS and dice.random() < .4 else (crew.person(.1), f"{job}, {crew.house()}") if dice.random() < .5 else (crew.person(.1), job, crew.house()))
        if dice.random() < .5:
            guests.insert(dice.randint(0, len(guests)), (chief, top))
        others.append(f"<h2>{dice.choice(BOARDS[land])}</h2>" + crew.all([crew.card(*guest) for guest in guests]))
    if dice.random() < .15:                 # a daughter and its people
        title = dice.choice(DAUGHTERS[land]) if dice.random() < .6 else f"{dice.choice(HOUSES)} {dice.choice(FORMS)}"
        others.append(f"<h2>{title}</h2>" + crew.all([crew.card(crew.person(.1), dice.choice(tops)), crew.card(crew.person(.1), dice.choice(staff))]))
    if dice.random() < .15:
        others.append(f"<p>{ {'de': 'Ehemaliger Geschäftsführer', 'fr': 'Ancien gérant'}.get(land, 'Former CEO') } {crew.person(0)}</p>")
    body = "".join([*others, ours] if dice.random() < .25 and head else [ours, *others])

    line = dice.choice(before)
    legal = f"<h1>{law.title()}</h1>" + _lines(f"Acme {dice.choice(['', dice.choice(FORMS)])}".strip(), "Hauptstraße 1, 12345 Musterstadt", *([f"{line} {chief}"] if dice.random() < .7 else [line, chief]), dice.choice(["HRB 1234", "USt-IdNr.: DE 123", "Tel. 0201 471100"]))
    if dice.random() < .4:
        legal += _lines(f"{dice.choice(['Datenschutzbeauftragter:', 'Webdesign:', 'Hosting:', 'Data protection officer:'])} {crew.person(0)}")
    pages = {}
    if "team" in where:
        pages[team] = body
    if where == "about":
        pages[about] = _lines("We began in 1990.") + body
    if "law" in where:
        pages[law] = legal
        if where == "law" and others and dice.random() < .5:
            pages[about] = _lines("We began in 1990.") + "".join(others)
    front = "<h1>Acme</h1><p>We make good things.</p>" + (others[0] if others and where != "law" and dice.random() < .2 else "")
    return address, front + "".join(f"<a href='/{name}'>{name.replace('-', ' ')}</a>" for name in pages) + f"<p>© 2026 Acme {dice.choice(['', dice.choice(FORMS)])}</p>", pages, chief
