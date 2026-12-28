"""What a robots.txt says to one robot (RFC 9309).

Python has a parser of its own, but only newer versions follow the standard: in 3.15 it does, in 3.10 it takes the first
line that fits instead of the longest and does not know the signs * and $. A site should get the same manners from both."""
from __future__ import annotations

import re
from urllib.parse import unquote


class Rules:
    """The lines under the robot's own name, or else the ones under the star. No lines: everything is allowed."""

    def __init__(self, text: str = "", robot: str = "*") -> None:
        said: dict[str, list[tuple[str, str]]] = {}         # only for us and for the star: a file may name thousands of others
        names: set[str] = set()         # which of the two the next lines are for
        complete = False                # these lines have begun: another name starts a new list
        for line in text.splitlines():
            key, _, value = line.partition("#")[0].partition(":")
            key, value = key.strip().lower(), value.strip()
            if key == "user-agent":
                name = re.match(r"\*|[a-z_-]+", value.lower())      # "Whorunsit/0.1" is whorunsit
                names = (set() if complete else names) | {name.group() if name else ""} & {robot, "*"}
                complete = False
                for one in names:
                    said.setdefault(one, [])
            elif key in ("allow", "disallow", "crawl-delay"):
                complete = True
                for one in names:
                    said[one].append((key, value))
        lines = said.get(robot, said.get("*", []))
        delays = [re.match(r"\d{1,9}(?:\.\d+)?", value) for key, value in lines if key == "crawl-delay"]
        #: The seconds the site wants between two requests ("Crawl-delay"), 0 when it says nothing.
        self.delay = max((float(delay.group()) for delay in delays if delay), default=0.0)
        self._paths = [(value, key == "allow") for key, value in lines if key != "crawl-delay" and value]

    def allow(self, path: str) -> bool:
        """The longest line that means this path decides; between two of one length the friendlier one."""
        path = unquote(path)
        return max(((len(line), allowed) for line, allowed in self._paths if _means(line, path)), default=(0, True))[1]


def _means(line: str, path: str) -> bool:
    """`/team/*.html$` has two signs, * for anything and $ for the end. We look for it piece by piece and not with a
    regular expression, because a hostile file could keep that busy for hours."""
    first, *pieces = (unquote(piece) for piece in line.removesuffix("$").split("*"))
    if not path.startswith(first):
        return False
    at, end = len(first), len(path)
    if line.endswith("$"):
        if not pieces:
            return at == end
        last = pieces.pop()
        if not path.endswith(last):
            return False
        end -= len(last)
    for piece in pieces:
        found = path.find(piece, at, end)
        if found < 0:
            return False
        at = found + len(piece)
    return at <= end
