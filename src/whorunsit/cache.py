"""A reader with a memory on disk: a page that was read this week is not asked for again. Older ones are deleted at the next start."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import threading
import time
from dataclasses import asdict
from pathlib import Path

from .find import Reads
from .web import Page, Reader

DAYS = 7
_OURS = re.compile(r"[0-9a-f]{40}\.(?:gz|\d+-\d+)")            # nobody else's files, whatever folder was typed. The second kind was being written when the program ended
_FOR_NOW = ("too slow", "cannot connect", "refused")            # tomorrow this may be over, so it is not kept


class Kept:
    """Reads like `Reader` and keeps what it reads in `folder`, one file for a page. Delete the folder and it is forgotten."""

    def __init__(self, folder: str | Path, reader: Reads | None = None) -> None:
        self.folder, self._reader = Path(folder).expanduser(), reader or Reader()
        self.folder.mkdir(parents=True, exist_ok=True)
        for file in self.folder.iterdir():
            try:
                if _OURS.fullmatch(file.name) and time.time() - file.stat().st_mtime >= DAYS * 86_400:
                    file.unlink()
            except OSError:
                pass                        # somebody else was faster

    def get(self, url: str) -> Page:
        """One page, from the folder if it is there and fresh. Never raises."""
        file = self.folder / f"{hashlib.sha256(str(url).encode('utf-8', 'replace')).hexdigest()[:40]}.gz"
        try:
            if time.time() - file.stat().st_mtime < DAYS * 86_400:
                return Page(**json.loads(gzip.decompress(file.read_bytes())))
        except (OSError, EOFError, TypeError, ValueError):
            pass                            # not there, or half a file
        page = self._reader.get(url)
        if page.reason not in _FOR_NOW:
            half = file.with_suffix(f".{os.getpid()}-{threading.get_ident()}")
            try:
                half.write_bytes(gzip.compress(json.dumps(asdict(page)).encode(), 5))
                half.replace(file)
            except OSError:
                pass                        # a full disk is no reason to have no answer
        return page
