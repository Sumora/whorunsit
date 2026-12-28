"""Which words are the name of a person. All of them are invented."""
import pytest

from whorunsit import names
from whorunsit.names import as_written, clean, is_known, names_in, same, surely_same, written


@pytest.mark.parametrize("text, name", [
    ("Ann Lee", "Ann Lee"), ("Ann Lee, PhD", "Ann Lee"), ("Dr Ann Lee", "Ann Lee"), ("Dr.-Ing. Jörg Holm", "Jörg Holm"), ("Prof. Dr. med. Eva Brandt", "Eva Brandt"), ("Dott.ssa Anna Riva", "Anna Riva"), ("Mag. (FH) Eva Holm", "Eva Holm"),
    ("Mgr. Ing. Petr Novotny, CSc.", "Petr Novotny"), ("Ann Lee MBA", "Ann Lee"), ("Ann Lee, Ph.D., CPA", "Ann Lee"), ("Annabel (Ann) M. Lee", "Annabel M. Lee"), ("Robert 'Bob' Ray", "Robert Ray"), ("ANN LEE", "ANN LEE"), ("H. Lee", "H. Lee"),
    ("Bo Ray Jr.", "Bo Ray"), ("Marie-Claire du Pré", "Marie-Claire du Pré"), ("Jan van der Berg", "Jan van der Berg"), ("María José Fernández de la Torre", "María José Fernández de la Torre"), ("Seán O’Hara", "Seán O’Hara"),
    ("Nagy Anna", "Nagy Anna"), ("Олена Коваль", "Олена Коваль"), ("д-р Иван Петров", "Иван Петров"), ("Γιώργος Παππάς", "Γιώργος Παππάς"), ("דנה לוי", "דנה לוי"), ("山田 花子", "山田 花子"), ("山田花子", "山田花子"), ("Mr. Phil Cole", "Phil Cole"), ("Dr. phil. Bo Ray", "Bo Ray"),
    ("Ann Lee Ann Lee", "Ann Lee"), ("Ann M. Lee Ann M. Lee", "Ann M. Lee"),
    ("PHIL COLE", "PHIL COLE"), ("M. Lee", "M. Lee"), ("M. Bo Ray", "Bo Ray"), ("Dr.med.dent. Bo Ray", "Bo Ray"),
    # Words that mean something are names all the same behind a first name that we know.
    ("Ann Baker", "Ann Baker"), ("Bo Writer", "Bo Writer"), ("Taylor Law", "Taylor Law"), ("Jordan Lee", "Jordan Lee"), ("Dana Holland", "Dana Holland"), ("Bo Church", "Bo Church"),
])
def test_somebodys_name_without_titles_and_degrees(text, name):
    assert clean(text) == name


@pytest.mark.parametrize("text", [
    "", "Ann", "ann lee", "Dipl.-Ing.", "B. Eng.", "CEO", "Founder & CEO", "Managing Director", "Head of Sales", "Unsere Leistungen", "Im Betrieb", "Nos Services", "Learn More", "Read More", "Our Team", "Meet Ann", "Pay My Bill", "Ann And Bo Company",
    "New York", "San Mateo", "South Africa", "Virginia Texas", "Stone Ventures", "Globex Power", "Acme GmbH", "Cloud Services", "Privacy Policy", "Customer Success", "AI Governance", "Ann Lee 2024", "ann@acme.com", "Ann Lee Bo Ray Dana Cole Eva",
    "Geschäftsführung", "Datenschutz", "За нас", "наша команда", "Personal Assistant", "Ann Director", "https://acme.com", "Marketing Team",
    "Frau Lee", "Ann lee", "Ann de", "de Ann Lee", "Angel Investor", "Norway House", "Sunday Opening", "June Prices", "代表取締役", "Ann (Lee)", "Ann-",
    "Dr. rer. nat.",
])
def test_words_with_capitals_that_are_nobodys_name(text):
    assert clean(text) == ""


def test_a_first_name_that_we_know():
    assert is_known("Ann Lee") and is_known("Nagy Anna") and is_known("Marie-Claire du Pré") and is_known("Иван Петров")
    assert not is_known("Cloud Kitchen") and not is_known("Quarx Zyxt") and not is_known("# Faker")


@pytest.mark.parametrize("text, found", [
    ("Bo Ray and Ann Lee founded Acme in 2016.", ["Bo Ray", "Ann Lee"]), ("Meet Ann Lee, our CEO", ["Ann Lee"]), ("“We are proud”, said Ann Lee, CEO of Acme, on Monday.", ["Ann Lee"]), ("CEO Ann Lee CTO Bo Ray", ["Ann Lee", "Bo Ray"]),
    ("He came from Globex. Ann Lee followed.", ["Ann Lee"]), ("Acme Robotics opens a plant in New York.", ["Acme Robotics"]), ("Dr. Ann M. Lee leads us", ["Ann M. Lee"]), ("as did Ann van der Berg in May", ["Ann van der Berg"]), ("we sell bread", []),
    ("Ann Lee from Oslo met Bo Ray, Dana Cole and me", ["Ann Lee", "Bo Ray", "Dana Cole"]), ("Welcome Ann Lee", ["Ann Lee"]),
    ("Ann Lee Deputy Bo Ray", ["Ann Lee", "Bo Ray"]), ("Ann  Lee", []),
    ("Led by CEO Annabel ‘Ann’ Lee Jr., our team grows", ["Annabel Lee"]), ('We met Robert "Bob" Ray in May', ["Robert Ray"]),
    ("Olena Koval — CEO; Олена Коваль — директор", ["Olena Koval", "Олена Коваль"]),
])
def test_everybody_a_sentence_names(text, found):
    assert names_in(text) == found


@pytest.mark.parametrize("one, other, are", [
    ("Ann Lee", "Ann Lee", True), ("Ann Lee", "Ann M. Lee", True), ("Ann Lee", "ANN LÉE", True), ("Bob Ray", "Robert Ray", True), ("Annabel M. Lee", "Ann Lee", True), ("Jörg Holm", "Joerg Holm", True), ("A. Lee", "Ann Lee", True),
    ("Ann Lee", "Bo Lee", False), ("Ann Lee", "Ann Ray", False), ("Bill Cole", "Bo Ray", False), ("", "Ann Lee", False),
    ("Ann Lee Cole", "Ann Lee", True), ("Ann Lee", "Amy Lee", True), ("Ann Li", "Amy Li", False), ("Ann Li", "Ann Li", True), ("Ann", "Ann Lee", False),
    ("Karl Mueller", "Karl Müller", True),
])
def test_two_ways_to_write_one_name(one, other, are):
    assert same(one, other) is same(other, one) is are


@pytest.mark.parametrize("one, other, are", [
    ("Ann Lee", "ANN LÉE", True), ("Ann Lee", "Ann Kristin Lee", True), ("Bob Ray", "Robert Ray", True), ("Joe Ray", "Joseph Ray", True), ("Annabel M. Lee", "Annabel Lee", True), ("Jörg Holm", "Joerg Holm", True),
    ("Ann Lee", "Anders Lee", False), ("Ann Lee", "Amy Lee", False), ("A. Lee", "Ann Lee", False), ("Ann Lee", "Annabel Lee", True), ("Bo Ray", "Bodil Ray", False), ("Ann Lee", "Bo Lee", False), ("", "Ann Lee", False),
])
def test_a_brother_is_somebody_else(one, other, are):
    """What a register says makes sure of the very person only: in a family firm father, son and sister share the last name, and often the first letter."""
    assert surely_same(one, other) is surely_same(other, one) is are


@pytest.mark.parametrize("name, line, there", [
    ("Ann Lee", "Ann Lee, CEO", "Ann Lee"), ("Jorg Muller", "CEO: Jörg Müller", "Jörg Müller"), ("Ann Lee", 'Ann "Annie" Lee runs Acme', 'Ann "Annie" Lee'), ("Ann Lee", "Ann Marie Lee", "Ann Marie Lee"), ("Ann Marie Lee", "Ann Lee", "Ann Lee"),
    ("Ann Lee", "Ann Lee CEO Ann Lee", "Ann Lee"), ("Ann Lee", "Lee, Ann", "Lee, Ann"), ("Jan van der Berg", "Jan van der Berg", "Jan van der Berg"), ("Jan Berg", "Jan van der Berg", "Jan van der Berg"), ("ann lee", "ANN LEE", "ANN LEE"),
    ("Ann Lee", "Owned by Ann and Bo Lee", "Ann Lee"), ("Ann Lee", "Ann & Bo M. Lee, owners", "Ann Lee"), ("Bo Lee", "Owned by Ann and Bo Lee", "Bo Lee"), ("Jörg Holm", "Jörg und Eva Holm", "Jörg Holm"),
    # Two people, or none.
    ("Ann Lee", "Ann and the Lee family", ""), ("Ann Lee", "Ann, and Bo Lee", ""),
    ("Ann Lee", "Ann Cole, CEO, Bo Lee", ""), ("Ann Lee", "Ann Cole CEO Bo Lee", ""), ("Ann Lee", "Ann Cole Bo Lee", ""), ("Ann Lee", "Ann has grown Lee", ""), ("Ann Lee", "Joann Lee", ""), ("Ann Lee", "Ann Leeds", ""), ("Ann Lee", "", ""),
])
def test_a_name_in_the_letters_of_the_page(name, line, there):
    assert as_written(name, line) == there


def test_how_a_page_may_write_a_name():
    for text in ("ann lee", "ann marie lee", "ann m. lee", 'ann "annie" lee', "lee, ann"):
        assert written("Ann Lee").search(f"hello {text}, how are you")
    for text in ("ann leeds", "joann lee", "ann. she met bo ray, and then lee", "lee ann"):
        assert not written("Ann Lee").search(text)


@pytest.mark.parametrize("text", ["A'" * 50_000, "Aa " * 50_000, "Dr. " * 50_000, "(" * 50_000, "A.-" * 50_000, "“" * 50_000])
def test_a_text_built_to_hurt(text):
    assert clean(text) == "" and isinstance(names_in(text), list)
    assert not names.written("Ann Lee").search(text) and not as_written("Ann Lee", text)
