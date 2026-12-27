"""python -m whorunsit does the same as the command."""
import os
import pathlib
import subprocess
import sys

from whorunsit import __version__

SRC = pathlib.Path(__file__).parent.parent / "src"


def run(*words):
    return subprocess.run([sys.executable, "-W", "error", "-m", "whorunsit", *words], env={**os.environ, "PYTHONPATH": str(SRC)}, capture_output=True, text=True, timeout=60, check=False)


def test_runs_as_a_module():
    done = run("--version")
    assert (done.returncode, done.stdout, done.stderr) == (0, f"whorunsit {__version__}\n", "")


def test_hands_on_the_exit_code():
    done = run("ann lee")
    assert (done.returncode, done.stdout, done.stderr.count("\n")) == (2, "", 1)
