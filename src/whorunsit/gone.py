"""Has somebody gone? What the pages say of a person who has died, left, or was replaced.

A team page goes on showing a card for months after somebody has left, and the news of the same website says goodbye to them. So all pages that
were read are asked about whoever is to be named. A word of death or of leaving counts when it is said of this very person: it stands right before
the name ("the late Ann Lee"), behind it in the same sentence with nobody else between ("Ann Lee, who built Acme, has retired"), or in the next
sentence when that begins with "She" or "Ms Lee". And what they left has to be this company: "Ann Lee left Globex to found Acme" says the opposite.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from itertools import islice

from . import names, titles
from .words import WORD, find, fold

MOST_MENTIONS = 300             # of one person on one page: whoever stands there more often is no person but a trap
_BEFORE = ("dead, before the name", "left, before the name")
_BEHIND = ("dead, behind the name", "left, behind the name")
_FORMER = re.compile(r"\b(?:former|formerly|ex|erstwhile|ehemalige[rn]?|fruhere[rn]?|ancien(?:ne)?|antigu[oa]|voormalige?|tidigare|tidligere|byl[ya]|byvaly|byvala)[\s-]+([^,.;|]{0,60})$")
_TOOK_OVER = re.compile(r"\b(?:takes?|took|taken|taking) (?:over|charge|the helm|the reins)\b[^.;]{0,60}\bfrom ([^.;,]{0,60})$")
_COMES = re.compile(r"\s*(?:,? (?:who )?(?:is|has been|was)(?: now| the new| named| appointed)|,? (?:now|joins|joined|becomes|became|returns|takes over|took over|succeeds|succeeded|founded|started|launched|leads|runs)\b)")
_A_RELATIVE = re.compile(r"\b(?:father|mother|dad|mom|mum|parents?|husband|wife|spouse|son|daughter|brother|sister|uncle|aunt|grand\w+|friend|mentor|predecessor|colleague|vater|mutter|bruder|schwester|"
                         r"pere|mere|frere|padre|madre|hermano|fratello|marido|marito|mari)\b")
_NOT_THEY = re.compile(r"\b(?:says?|said|thinks|believes|hopes|told|explains|writes|knows|when|because|if|that|which|while|whose|before|never|not|nearly|almost)\b|:")
_TO_COME_HERE = re.compile(r"\b(?:to|and) (?:start|found|build|launch|join|create|set up|run|lead)(?:s|ed)?\b[^.]{0,40}\b(?:ourcompany|(?:the|our|her|his|their) (?:own )?(?:company|business|firm))\b|"
                          r"\band (?:founded|started|built|launched|joined)\b")
_THEIR_POST = re.compile(r"[^.;,]{0,30}\bourcompany\b|(?:(?:the|our|its|her|his|their|day|active|all)\b[\s-]*){0,2}(?:to-day|company|business|firm|role|post|position|job|helm|board(?! of (?!ourcompany))|duties|"
                         r"management|leadership|executive|operations|ceo|chief|managing|president|office|work\w*|service|this|end|start|age|close)\b|\d")
#: "She is", and whatever stands between that and the job. A verb of the past is none of them.
_IS = re.compile(r"\b(?:is|has been|serves as|acts as|leads|runs|heads|ist|est|es|jest|ar|er|je)\b([^.;|()]{0,40}?)$")
_IS_NOW = re.compile(r"(?:\W|(?:now|today|still|also|both|our|the|its|again|since \d{4}|currently|group|founder|owner|chair\w*|co-?founder|president|and|an?|heute|unsere?|la|le|el|der|die)\b)*")
_CLAUSE = re.compile(r"[.;|]|, | and | & | und | et | y ")
_SENTENCE = re.compile(r"(?<=[^\W\d_]{2}[.!?])\s+(?=[^\W\da-z_])|(?<=[)\"”\d][.!?])\s+(?=[^\W\da-z_])")
_SHE = r"(?:she|he|they|sie|er|elle|il|ella|el|lei|lui|(?:mr|ms|mrs|dr|frau|herr)\.? {last}|{last}|{first})\b"


def has_gone(name: str, pages: Iterable[Sequence[str]], ours: Sequence[str]) -> bool:
    """Do these pages, each a list of lines, say that somebody is not at this company any more?"""
    words = WORD.findall(fold(name))
    if len(words) < 2:
        return False
    first, last = words[0], words[-1]
    called = names.written(name)
    company = re.compile("|".join(rf"(?<![\w-]){re.escape(one)}(?![\w-])" for one in sorted(ours, key=len, reverse=True) if len(one) > 1) or r"(?!)", re.I)
    again = re.compile(_SHE.format(first=re.escape(first), last=re.escape(last)))
    for lines in pages:
        left = MOST_MENTIONS
        for at, line in enumerate(lines):
            if left > 0 and last in fold(line) and first in fold(line):
                under = lines[at + 1] if at + 1 < len(lines) and len(line) <= 60 and len(lines[at + 1]) <= 90 else ""
                left -= max(1, min(left, line.count(name.split()[-1])))
                if _says_so(company.sub("Ourcompany", line), company.sub("Ourcompany", under), called, again, ours):
                    return True
    return False


def _says_so(line: str, under: str, called: re.Pattern[str], again: re.Pattern[str], ours: Sequence[str]) -> bool:
    sentences, left = _SENTENCE.split(line), MOST_MENTIONS
    for at, sentence in enumerate(sentences):
        plain = fold(sentence)
        for mention in islice(called.finditer(plain), left):
            left -= 1
            before, behind = plain[max(0, mention.start() - 200):mention.start()], plain[mention.end():mention.end() + 200]
            about = [(sentence if len(sentence) == len(plain) else plain, plain, mention.end())]        # this sentence, and those that go on about them
            for after in sentences[at + 1:at + 3]:
                follows = again.match(fold(after))
                if not follows:
                    break
                about.append((after, fold(after), follows.end()))
            if _before(before, behind) or any(_behind(*one) for one in about):
                return True
            if any(_is_past(*one) for one in about) and not any(_is_chief_today(*one, ours) for one in about):
                return True
            if under and not behind.strip(" ,.") and titles.posts(under.replace("Ourcompany", ours[0] if ours else "")) == [] and _is_over(fold(under)) and not any(map(names.is_known, names.names_in(under))):
                return True                 # a card: "Ann Lee", and under it "Former CEO"; but not "Former CEO Bo Ray"
    return False


def _is_over(title: str) -> bool:
    return bool(find(title, *titles.RUNS)) and (bool(find(title, "former")) or bool(titles.passed(title)))


def _before(before: str, behind: str) -> bool:
    """"The late founder Ann Lee", "Bo Ray succeeds Ann Lee", "former Acme CEO Ann Lee"."""
    hits = find(before, *_BEFORE)
    if hits and _only_links(before[hits[-1].end:]) and not re.search(r"[.;:|]", before[hits[-1].end:]):
        return not re.search(r"\b(?:fired|dismissed|replaced|removed|succeeded) by\b", before[-60:])
    from_them = _TOOK_OVER.search(before)
    if from_them and _only_links(from_them[1]):
        return True                         # "Bo Ray has taken over as chief executive from Acme co-founder Ann Lee"
    former = _FORMER.search(before)
    return bool(former) and bool(find(former[1], *titles.RUNS)) and _only_links(former[1]) and ("ourcompany" in former[1] or not _COMES.match(behind))


def _only_links(between: str) -> bool:
    """What may stand between the word and the name: "the passing of our dear founder and friend Dr. Ann Lee"."""
    for hit in reversed(find(between, *titles.RUNS, "chief of", "small words", "before a name", "and")):
        between = between[:hit.start] + between[hit.end:]
    return all(word in ("ourcompany", "dear", "beloved", "longtime", "friend", "s") for word in WORD.findall(between))


def _is_chief_today(sentence: str, plain: str, start: int, ours: Sequence[str]) -> bool:
    """"Ann Lee is President and CEO of Acme": then "a partner from 2011 to 2015" is only what she was before. But not "is CEO of Acme (2012-2019)" nor "is now CEO of Globex"."""
    sentence, behind = (sentence if len(sentence) == len(plain) else plain)[start:start + 300], plain[start:start + 300]
    for hit in find(behind, "runs", "managing", "presides"):
        now, ends = _IS.search(behind[:hit.start]), hit.start + len(_CLAUSE.split(behind[hit.start:])[0])
        whole = re.split(r"[.;|]", sentence[hit.start:])[0]
        if (now and not names.names_in(sentence[:now.start()]) and _IS_NOW.fullmatch(now[1]) and not titles.passed(behind[hit.start:ends + 25])
                and any(post.whole for post in titles.posts(sentence[hit.start:ends], [*ours, "Ourcompany"])) and titles.leads(whole, [*ours, "Ourcompany"])):
            return True
    return False


def _behind(sentence: str, plain: str, start: int) -> bool:
    """"Ann Lee, who built Acme, has retired", but not "Ann Lee says that her brother has left Globex"."""
    behind = plain[start:start + 220]
    if re.match(r",?\s*\(?(?:\*|born )?\s*(1[89]\d\d|20[01]\d)\s?-\s?(?:†\s?)?((?:19|20)\d\d)\b", behind) or "†" in behind[:40]:
        return True                         # "Ann Lee (1950-2021)"
    if re.match(r"\s*'s (?:sudden |untimely )?(?:death|passing|funeral|successor|resignation|retirement|departure)\b", behind):
        return True
    for hit in find(behind, *_BEHIND):
        between, rest = behind[:hit.start], behind[hit.end:]
        if _NOT_THEY.search(between) or _A_RELATIVE.search(between) or names.names_in(sentence[start:start + hit.start]) or _TO_COME_HERE.search(rest):
            continue
        if hit.kind == _BEHIND[0] or not _another(rest):
            return True
    return False


_WAS = re.compile(r"\b(?:war|was|etait|fue|era|foi|var|byl[ay]?)\b[^.;|]{0,30}$")


def _is_past(sentence: str, plain: str, start: int) -> bool:
    """A post they had here has ended: "CEO, 2012-2019"."""
    behind = plain[start:start + 220]
    for begin, end in titles.passed(behind):
        if _WAS.search(behind[:begin]) and not names.names_in(sentence[start:start + end]):
            job = re.split(r"[.;|(]", behind[end:end + 90])[0]           # "war von 2012 bis 2019 Geschäftsführerin", with the job behind the years. The whole clause: "... und Gesellschafterin der Globex GmbH" is no farewell to us
            first = next(iter(find(job, *titles.RUNS)), None)
            rest = job[first.end:] if first and first.start <= 12 else "none"
            for hit in reversed(find(rest, *titles.RUNS, "and")):
                rest = f"{rest[:hit.start]} {rest[hit.end:]}"
            if re.fullmatch(r"\W*(?:(?:der|des|die|unserer?s?|de|del|av|i|ourcompany|firma|unternehmens?|gesellschaft|gmbh|mbh|ag|kg|ug|ohg|co|as|ab|sa|sarl|sas|srl|spa)\b\W*)*", rest):
                return True
        bracket = re.search(r"\(\s*$", behind[:begin])            # the years in "studied in Essen (1990-1995)" say something of the words right before them only
        clause = re.split(r"[(|;,:]|\b(?:and|und|et|y|was|is|as)\b" if bracket else r"[(|;]|, (?=who|which|and)", behind[:bracket.start() if bracket else begin])[-1]
        if bracket and not _only_links(clause.replace("interim", " ")):
            continue                        # "CEO (2012-2019)", but not "Managing Director Globex (2012-2019)"
        if (find(clause, *titles.RUNS, "interim") or re.search(r"\b(?:led|ran|headed|leitete|dirigea|dirige|project lead(?:er)?)\b", clause)) and not names.names_in(sentence[start:start + begin]):
            return True                     # "CEO, 2012-2019", "interim CEO until 31 March 2026"
    return False


def _another(rest: str) -> bool:
    """What they left is named, and it is not this company: "resigned from Globex", "retired from tennis"."""
    left = re.match(r"\s*(?:from|of|at|as)\s+(.*)", fold(rest))
    return left is not None and not _THEIR_POST.match(left[1])
