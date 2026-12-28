"""Has somebody gone? What pages say of people who died, left or were replaced, and words that only sound like it."""
import time
from datetime import date

import pytest

from whorunsit.gone import has_gone

NEXT_YEAR = date.today().year + 1


def gone(*lines, name="Ann Lee", ours=("Acme", "acme")):
    return has_gone(name, [list(lines)], ours)


@pytest.mark.parametrize("text", [
    "Our late founder Ann Lee believed in bread.", "In memory of Ann Lee.", "Tributes to our founder and friend, Ann Lee", "Ann Lee (1950–2021) began with one oven.", "Ann Lee, 1950-2021", "Ann Lee, who built Acme, died in March.", "Ann Lee passed away in March.",
    "Ann Lee opened the first shop in 1990. She died in 2019.", "Nachruf auf Ann Lee", "Unsere Gründerin Ann Lee ist im Mai verstorben.", "Ann Lee nous a quittés en mars.", "Ann Lee falleció en marzo.", "Ann Lee zmarła w marcu.", "Ann Lee's death leaves a gap.",
])
def test_who_has_died(text):
    assert gone(text)


@pytest.mark.parametrize("text", [
    "Ann Lee has stepped down as CEO.", "Ann Lee will step down at the end of the month.", "Ann Lee has left Acme to grow olives.", "After ten years Ann Lee left the company.", "Ann Lee retired in 2023.", "Ann Lee, our founder, has retired.", "Ann Lee is no longer with us at Acme.",
    "Bo Ray succeeds Ann Lee as chief executive.", "Bo Ray replaces founder Ann Lee.", "Bo Ray has taken over as chief executive from Acme co-founder Ann Lee, who joins the board.", "Ann Lee was succeeded by Bo Ray.", "Former CEO Ann Lee opened the fair.",
    "Former Acme CEO Ann Lee joins Globex.", "Farewell to Ann Lee", "Ann Lee sold the company in 2020.", "The resignation of managing director Ann Lee came as a surprise.", "Ann Lee ran the bakery. Ms Lee retired in May.", "Ann Lee, CEO until 2021, sits on the board.",
    "Ann Lee (CEO, 2012–2019)", "Ann Lee is interim CEO until 31 March 2020.", "Ann Lee is on maternity leave.", "Ann Lee ist aus dem Unternehmen ausgeschieden.", "Nachfolger von Ann Lee ist Bo Ray.", "Bo Ray folgt auf Ann Lee.", "Die ehemalige Geschäftsführerin Ann Lee",
    "Ann Lee geht in den Ruhestand.", "Ann Lee prend sa retraite.", "Bo Ray succède à Ann Lee.", "Ann Lee ha lasciato la guida.", "Ann Lee dejó la empresa en mayo.", "Ann Lee vertrekt bij Acme.", "Ann Lee går i pension.", "Ann Lee odeszła na emeryturę.",
])
def test_who_has_left_or_was_replaced(text):
    assert gone(text)


@pytest.mark.parametrize("text", [
    "Ann Lee is our CEO.", "Ann Lee left Globex to found Acme.", "Ann Lee, who left Globex in 2012, founded Acme.", "Former Globex engineer Ann Lee founded Acme.", "Former head of sales Ann Lee is now CEO of Acme.", "Ann Lee retired from tennis in 2010.", "Ann Lee has resigned from the board of Globex.",
    "Ann Lee succeeds Bo Ray as chief executive.", "Ann Lee succeeded founder Bo Ray in May.", "Ann Lee takes over from Bo Ray.", "Ann Lee pays tribute to Bo Ray, who died on Monday.", "Bo Ray, who has retired, handed the keys to Ann Lee.", "When her husband died, Ann Lee took over.",
    "Ann Lee founded Acme after her father died.", "Ann Lee says that paper died this year.", "Ann Lee never left the company.", "Ann Lee (born 1981) runs Acme.", "Ann Lee, CEO since 2012", f"Ann Lee is interim CEO until June {NEXT_YEAR}.", "Ann Lee (CEO, 2012 - today)",
    "Ann Lee, Founder & CEO (Stone College 2009-2013)", "Ann Lee, CEO, left, and Bo Ray at the new office", "Ann Lee quit her job as a nurse to start the company.", "The late bus brought Bo Ray home. Ann Lee waited.", "Bo Ray has stepped down. Ann Lee now leads Acme.", "Bo Ray was dismissed by Ann Lee.", "",
])
def test_words_that_only_sound_like_it(text):
    assert not gone(text)


@pytest.mark.parametrize("text", [
    "Ann Lee is President and CEO of Acme. She was a partner at Acme from 2011 to 2015.", "Ann Lee is the CEO of Acme. She was managing director of Acme Norway from 2015 to 2019.", "Ann Lee was sales director until 2019 and is chief executive since.",
    "Ann Lee has been our CEO since 2019. Before that she was managing partner from 2011 to 2018.", "Ann Lee ist Geschäftsführerin. Von 2011 bis 2015 war sie Partnerin.", "Ann Lee was a partner from 2011 to 2015. She is now the CEO.", "Ann Lee, CEO. Partner 2011-2015.",
])
def test_a_chief_who_held_another_post_here_before(text):
    assert not gone(text)


@pytest.mark.parametrize("text", ["Ann Lee is CEO of Acme (2012-2019).", "Ann Lee was CEO of Acme from 2012 to 2019. She is a painter.", "Ann Lee was CEO until 2019. She is now chair of Globex.", "Ann Lee is a former CEO of Acme, 2012-2019."])
def test_a_post_that_is_over_and_nothing_after_it(text):
    assert gone(text)


def test_a_card_for_somebody_who_was_the_chief():
    assert gone("Ann Lee", "Former CEO") and gone("Ann Lee", "CEO 2012-2019") and not gone("Ann Lee", "CEO") and not gone("Ann Lee", "Board member, former CEO of Globex")


def test_other_ways_to_write_the_name():
    assert gone("Ann Marie Lee has retired.") and gone("ANN LÉE has retired.") and gone("Lee, Ann has retired.") and not gone("Joann Lee has retired.") and not gone("Ann Leeds has retired.")
    assert not gone("Ann has retired.", name="Ann")


def test_the_companys_own_name_is_no_word_of_leaving():
    assert not gone("Ann Lee, founder of Last Exit, opens a shop.", ours=("Last Exit", "last-exit"))
    assert gone("Ann Lee has left Last Exit.", ours=("Last Exit", "last-exit"))


@pytest.mark.parametrize("text", ["the late " * 8000 + "Ann Lee", "Ann Lee " * 8000, "Ann Lee, " + "former " * 9000, "tributes to the founder and " * 1500 + "Ann Lee", "Ann Lee (" * 6000, "A" * 60_000 + " Ann Lee", "Ann Lee. She. " * 5000, "2012-2019 Ann Lee " * 4000])
def test_a_text_built_to_hurt(text):
    began = time.process_time()
    gone(text)
    assert time.process_time() - began < 8
