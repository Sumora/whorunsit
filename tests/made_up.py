"""A company, a website and a small model as they exist only in the tests. Every person, company and page in here is invented; the traps are the ones that real
pages set."""
import re

from whorunsit import ask, find
from whorunsit.web import Page

HOME = "https://acme.com/"


def cards(*people, box="div"):
    """A team page as most are built: one box for each person, name and job in lines of their own."""
    return "".join(f"<{box}>" + "".join(f"<p>{line}</p>" for line in person) + f"</{box}>" for person in people)


def rows(*people):
    """The same without boxes: one line after the other."""
    return "".join(f"<p>{line}</p>" for person in people for line in person)


class Website:
    """Acme's website. Knows its pages by heart and writes down which were asked for."""

    def __init__(self, front="", at=HOME, title="Acme", **pages):
        self.asked = []
        self.pages = {at: page(front, title=title)}
        for name, body in pages.items():
            self.pages[at + name.replace("__", "/").replace("_", "-")] = page(body, title=title)

    def get(self, url):
        self.asked.append(url)
        body = self.pages.get(url)
        return body if isinstance(body, Page) else Page(url, 200, body) if body else Page(url, 404, "", "not found")

    def site(self, address="acme.com"):
        return find.Site(find._start(address), self)


def page(body, title="Acme", head=""):
    return f"<!doctype html><html><head><title>{title}</title>{head}</head><body>{body}</body></html>"


def links(*names):
    return "".join(f"<a href='/{name}'>{name.replace('-', ' ')}</a>" for name in names)


class Says:
    """A small model that says what the test wants. `picks` are (words of an excerpt, name, job, class); the number of the excerpt is looked up. `doubts` is
    what the sceptic answers, one line for everybody or a line for a name."""

    def __init__(self, *picks, doubts="YES;THIS;TOP;YES;NO;95", last="NOTHING;"):
        self.last = last
        self.picks, self.doubts, self.asked, self.troubles, self.priced = picks, doubts, [], [], True

    def paying_from(self, purse):
        return self

    def ask(self, system, user):
        self.asked.append((system, user))
        if self.picks == (None,):
            return None
        if system == ask.LAST:
            return self.last
        if "CLAIM:" in user:
            name = user.split("CLAIM: ")[1].split(" | ")[0]
            return self.doubts if isinstance(self.doubts, str) else self.doubts.get(name)
        rows = [row for row in user.splitlines() if re.match(r"\d+ \(", row)]
        number = {words: next((at for at, row in enumerate(rows, 1) if words in row), 0) for words, *_ in self.picks if isinstance(words, str)}
        return "\n".join(f"{number.get(words, words)};{name};{job};{kind}" for words, name, job, kind in self.picks) or "NONE"
