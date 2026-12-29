"""What a reader saw without a key on websites that many people know: backers with their own company behind an @, somebody of the partner programme as the chief, a chief whose line ends with
"LinkedIn". Every person and company in here is invented."""
import pytest
from made_up import Website, cards, links

from whorunsit import titles
from whorunsit.find import whorunsit


def rules(site="acme.com", front="", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", **pages), model=None, register=False)


def team(*people):
    return rules(team="<h1>Our team</h1>" + cards(("Kim Fox", "Accounts"), *people, ("Tim Roe", "Support")))


@pytest.mark.parametrize("grade", ["Principal Engineer", "Senior Principal Engineer", "Principal Designer", "Principal Scientist", "Principal Developer", "Ingénieur principal", "Partner Manager", "Senior Partner Manager", "Partner Lead", "Partner Engineer", "Founder's Associate",
                                   "Founders Associate", "Founder Associate", "CEO Office"])
def test_a_grade_is_no_principal_and_no_partner(grade):
    assert not team(("Bo Ray", grade)) and not team(("Ann Lee", "CEO"), ("Bo Ray", grade)).others


@pytest.mark.parametrize("title", ["Principal", "Principal Dentist", "Principal Solicitor", "Principal Architect", "Principal & Owner", "Principal, Director of Surveying", "Partner", "Partner, Lead Production", "Partner and consultant", "Managing Principal"])
def test_whoever_has_the_practice_is_one(title):
    assert team(("Bo Ray", title)).name == "Bo Ray"


@pytest.mark.parametrize("title", ["Founder @ Globex", "Co-founder & CTO @ Segment", "Co-founder, CSO @ Cmd", "CEO & Co-founder @ Division", "Managing Director @Globex"])
def test_behind_an_at_sign_stands_a_company(title):
    assert titles.leads(title, ["Acme"]) == 0 and not team(("Bo Ray", title))


@pytest.mark.parametrize("title", ["CEO @ Acme", "CEO @acme", "@annlee • CEO", "@AnnLee • CEO", "CEO • @annlee", "@annlee, Founder & CEO"])
def test_our_own_sign_and_her_own_name_there(title):
    found = team(("Ann Lee", title))
    assert found.name == "Ann Lee" and "annlee" not in found.job.lower()


@pytest.mark.parametrize("link", ["| LinkedIn", "| Linkedin", "· LinkedIn", "| X", "| Twitter", "| LinkedIn | X", "- LinkedIn profile", "| Read bio", "View profile"])
def test_the_name_of_a_link_is_no_company(link):
    found = rules(about="<h1>Acme</h1><h2>Management team</h2>" + "".join(f"<p>{line}</p>" for line in (f"Ann Lee, Chief Executive Officer {link}", f"Bo Ray, Chief Financial Officer {link}")))
    assert (found.name, found.job) == ("Ann Lee", "Chief Executive Officer")


@pytest.mark.parametrize("head", ["", "<h2>Over $30M raised</h2>"])
def test_the_picture_says_whose_founder_he_is(head):
    """The text of the picture has the whole title, and the card beside it has it in pieces."""
    def backer(name, job, house):
        return f"<div><img alt='{name}, {job} at {house}'><div><p>{name}</p><p>{job}</p></div><p>{house}</p></div>"

    page = "<h1>Acme</h1>" + cards(("Ann Lee", "Founder & CEO"), ("Kim Fox", "Accounts")) + head + backer("Bo Ray", "Founder & CTO", "Clear Lane") + backer("Dana Cole", "Founder & CEO", "Redfield") + backer("Tim Roe", "President", "Zed Foundation")
    found = rules(company=page)
    assert found.name == "Ann Lee" and not found.others and found.but == "found by rules alone"


def test_the_picture_says_the_same_of_ours():
    page = "<h1>Our team</h1>" + "".join(f"<div><img alt='{name}, {job} at Acme'><p>{name}</p><p>{job}</p></div>" for name, job in (("Ann Lee", "Founder & CEO"), ("Bo Ray", "Head of Sales")))
    assert rules(team=page).name == "Ann Lee"


@pytest.mark.parametrize("part", ["Anzeigen", "Vertrieb", "den Vertrieb", "Herstellung", "Marketing"])
def test_who_answers_for_a_part_of_the_paper(part):
    page = f"<h1>Impressum</h1><p>Acme Verlag GmbH</p><h3>Verantwortlich für {part}</h3><p>Bo Ray</p>"
    assert not rules("acme.de", impressum=page) and rules("acme.de", impressum=page + "<h3>Geschäftsführung</h3><p>Ann Lee</p>").others == ()


@pytest.mark.parametrize("what", ["den Inhalt", "Inhalt", "die Inhalte dieser Website", "diese Internetseite", "den redaktionellen Teil und die Homepage", "journalistisch-redaktionelle Inhalte"])
def test_who_answers_for_the_website_is_somebody(what):
    assert rules("acme.de", impressum=f"<h1>Impressum</h1><p>Acme</p><p>Verantwortlich für {what}:</p><p>Ann Lee</p>").name == "Ann Lee"


@pytest.mark.parametrize("page, title", [("about", "Chairman of the Board of Management"), ("about", "Chair of the Management Board"), ("company", "Chairman of the Executive Board"), ("ueber_uns", "Vorsitzender des Vorstands")])
def test_the_chair_of_the_management_on_any_page(page, title):
    assert rules("acme.de" if page == "ueber_uns" else "acme.com", **{page: "<h1>Leadership</h1>" + cards(("Ann Lee", title), ("Bo Ray", "Member of the Board of Management"))}).name == "Ann Lee"


def test_of_two_on_our_team_page_the_one_whom_the_law_names():
    """Eight partners stand there with the same title, and the imprint names two of them."""
    page = "<h1>Our team</h1>" + cards(("Bo Ray", "Managing Partner"), ("Tim Roe", "Managing Director"), ("Ann Lee", "Managing Director"), ("Kim Fox", "Accounts"))
    found = rules("acme.de", team=page, impressum="<h1>Impressum</h1><p>Acme GmbH</p><p>Geschäftsführung: Ann Lee</p>")
    assert found.name == "Ann Lee"


def test_a_partner_of_a_daughter_beside_the_directors_whom_the_law_names():
    """A list of the whole crew has one "Managing Partner", and the imprint names the managing directors, whose titles stand nowhere else."""
    page = "<h1>Persons</h1>" + cards(("Bo Ray", "Managing Partner"), ("Kim Fox", "Team Leader"), ("Tim Roe", "Project Manager"))
    assert rules(team=page, imprint="<h1>Imprint</h1><p>Acme AG</p><p>Managing Directors: Ann Lee, Dana Cole</p>").name == "Ann Lee"


def test_a_degree_with_a_year_is_no_company():
    assert rules(about="<h1>Our board members</h1>" + cards(("Ann Lee", "Executive Director", "CA (SA). Appointed 2018"), ("Kim Fox", "Accounts"))).name == "Ann Lee"


@pytest.mark.parametrize("line", ["Globex Hotels, a family company from Leeds", "Globex Group, customer since 2015", "Globex Bank, with us since 2019"])
def test_half_a_sentence_about_the_company_of_a_customer(line):
    page = "<h1>About Acme</h1>" + cards(("Ann Lee", "Owner"), ("Kim Fox", "Accounts"), ("Dana Cole", "CEO", line))
    assert rules(about=page).name == "Ann Lee"


@pytest.mark.parametrize("line", ["Software engineer, worked at a bank before", "Banker, with us since 2019", "Leads the group from Leeds, a mother of two"])
def test_half_a_sentence_about_her(line):
    assert rules(about="<h1>About Acme</h1>" + cards(("Ann Lee", "CEO", line), ("Kim Fox", "Accounts"))).name == "Ann Lee"


@pytest.mark.parametrize("menu", ["ES IE", "DE EN", "FR NL EN", "EN | ES | PT"])
def test_the_languages_of_a_menu_are_nobody(menu):
    assert not rules(contact=f"<h1>Contact</h1><p>{menu}</p><h3>For Owners</h3><p>{menu.partition(' |')[0]}</p><p>Manuals</p>")


@pytest.mark.parametrize("head", ["For Owners", "For founders", "Für Inhaber", "Pour les dirigeants", "Voor eigenaren", "Para propietarios"])
def test_whom_a_page_is_for_is_no_title(head):
    assert not rules(about=f"<h1>Acme</h1><h2>{head}</h2><p>Bo Ray</p><p>Tim Roe</p>")


@pytest.mark.parametrize("said", ["Portræt af Bo Ray Lund", "Foto von Bo Ray Lund", "Retrato de Bo Ray Lund", "Portret van Bo Ray Lund"])
def test_the_text_of_a_picture_is_no_part_of_a_name(said):
    found = rules(team=f"<h1>Our team</h1><div><img alt='{said}'><p>Bo Ray Lund</p><p>CEO</p></div><div><img alt='Kim Fox'><p>Kim Fox</p><p>Accounts</p></div>")
    assert found.name == "Bo Ray Lund"


def test_a_template_that_nobody_has_filled_in():
    small_print = "<p>+1 555-555-5556</p><p>Copyright © Company name</p>"
    assert not rules(front="<h1>Acme</h1>" + small_print, about="<h1>About us</h1>" + cards(("Tony Fox", "General manager"), ("Kim Fox", "Accounts")) + small_print + "<p>+1 555-555-5556</p>")


@pytest.mark.parametrize("said, job", [("Ann Lee, our Managing Director, joined in 2006.", "Managing Director"), ("Ann Lee is a designer, a cook and the developer of private clubs, and the founder of Acme.", "founder of Acme"), ("Ann Lee is the founder and CEO of Acme.", "founder and CEO of Acme")])
def test_the_job_is_shown_without_what_stands_around_it(said, job):
    assert rules(about=f"<h1>About Acme</h1><p>{said}</p>").job == job


@pytest.mark.parametrize("title, runs", [("Founder & Chair at Globex", False), ("Founder & CTO at Globex", False), ("Founder, Chair of the Globex Foundation", True), ("Founder & Chair", True)])
def test_founder_and_chair_of_the_same_other_company(title, runs):
    assert bool(titles.leads(title, ["Acme"])) == runs


@pytest.mark.parametrize("title", ["CEO @ Segment", "CEO @ Globex", "CEO @Globex"])
def test_a_careless_model_and_the_sign_of_another_company(title):
    from made_up import Says
    page = Website(links("team"), team="<h1>Our team</h1>" + cards(("Bo Ray", title), ("Kim Fox", "Accounts")))
    found = whorunsit("acme.com", reader=page, model=Says(("Bo Ray", "Bo Ray", "CEO", "TOP")), register=False)
    assert (found.level, found.but) in (("likely", f"the page says more: {title}"), ("", ""))


@pytest.mark.parametrize("title, note", [("Founder", True), ("Co-Founder & CTO", True), ("Founder and Owner", False), ("Founder & CEO", False)])
def test_a_founder_who_owns_it_runs_it(title, note):
    assert ("which does not say who runs it now" in team(("Bo Ray", title)).but) == note


def test_the_overview_of_a_product_is_no_page_about_the_company():
    """On the pictures of the product stand invented people, each with an "Owner"."""
    page = "<h1>Platform overview</h1><div><p>Owner</p><p>Bo Ray</p></div><div><p>Owner</p><p>Tim Roe</p></div>"
    front = "<a href='/platform'>Overview</a><a href='/platform/overview'>Everything it does</a>"
    assert not rules(front=front, platform=page, platform__overview=page)


def test_a_word_of_the_law_makes_no_founder():
    assert rules("acme.de", impressum="<h1>Impressum</h1><p>Acme GmbH</p><p>Vertreten durch: Ann Lee</p>").but == "found by rules alone"


DATA = '<script type="application/ld+json">{"@type": "Organization", "name": "Acme", %s"founder": {"@type": "Person", "name": "Bo Ray"}}</script>'


@pytest.mark.parametrize("old", ['"foundingDate": "1943-07-28", ', '"foundingDate": 1987, '])
def test_whoever_founded_it_so_long_ago_is_not_the_answer(old):
    assert not rules(front=DATA % old) and rules(front=DATA % '"foundingDate": "2015-11-04", ').name == "Bo Ray"


@pytest.mark.parametrize("sign", ["Family owned since 1965", "Est. 1978", "Founded in 1951 in a garage in Leeds", "Fondée à Lyon en 1974", "Gegründet 1989"])
@pytest.mark.parametrize("founder", ["<p>Our founders Bo Ray and Dana Cole, pictured with a dog.</p>", cards(("Bo Ray", "Founder"), ("Kim Fox", "Accounts"))])
def test_the_founder_of_an_old_house(founder, sign):
    page = f"<h1>About Acme</h1>{founder}<p>{sign}</p>"
    assert not rules(about=page) and rules(about=page.replace(sign, "Since 2016")).name == "Bo Ray"


def test_a_founder_on_the_team_page_is_there():
    assert rules(front="<p>Est. 1978</p>", team="<h1>Our team</h1>" + cards(("Bo Ray", "Founder"), ("Kim Fox", "Accounts"))).name == "Bo Ray"


@pytest.mark.parametrize("path", ["haendler-werkstatt__autohaus-ray__impressum", "dealers__ray-motors__imprint", "our-dealers__ray-motors__imprint", "forhandler__ray-bil__om-oss"])
def test_a_dealer_has_a_page_there_and_runs_nothing(path):
    page = "<h1>Impressum</h1><p>Autohaus Ray GmbH</p><p>Geschäftsführer: Bo Ray</p>"
    front = f"<a href='/{path.replace('__', '/')}'>Impressum</a>"
    assert not whorunsit("acme.de", reader=Website(front, at="https://acme.de/", **{path.replace("-", "_"): page}), model=None, register=False)


def test_the_owner_of_a_task_beside_the_chief():
    found = rules(about="<h1>About us</h1>" + cards(("Ann Lee", "CEO"), ("Kim Fox", "Accounts")), team="<h1>Support</h1><p>Features we look after</p><p>Owner: Bo Ray</p>")
    assert found.name == "Ann Lee" and not found.others
    both = rules(about="<h1>About us</h1>" + cards(("Ann Lee", "CEO"), ("Bo Ray", "Owner")))
    assert [both.name, *(one.name for one in both.others)] == ["Ann Lee", "Bo Ray"]


@pytest.mark.parametrize("head, here", [("About us", True), ("ABOUT US", True), ("Who works with us", True), ("Acme US", False), ("Our US office", False), ("Acme Polska", False)])
def test_about_us_is_no_country(head, here):
    from whorunsit import proof
    from whorunsit.passages import Passage
    assert proof.is_at_home(proof.Found("Ann Lee", "CEO", Passage("https://acme.com/about", "about", ("Ann Lee", "CEO"), head, "Ann Lee"))) == here
