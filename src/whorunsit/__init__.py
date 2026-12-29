"""Who runs this company? Give it a website: it names the person it finds there, and the page that says so."""

__version__ = "0.1.2"

from .core import Person, Proof
from .find import Answer, whorunsit

__all__ = ["Answer", "Person", "Proof", "__version__", "whorunsit"]
