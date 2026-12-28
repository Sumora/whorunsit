"""Who runs this company? Give it a website; it names the person and the pages that say so."""

__version__ = "0.1.1"

from .core import Person, Proof
from .find import Answer, whorunsit

__all__ = ["Answer", "Person", "Proof", "__version__", "whorunsit"]
