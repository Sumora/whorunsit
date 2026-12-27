"""What `import whorunsit` gives."""
import ast
import pathlib
import subprocess
import sys

import whorunsit

HOME = pathlib.Path(whorunsit.__file__).parent


def test_one_function_and_what_it_gives_back():
    assert whorunsit.__all__ == ["Answer", "Person", "Proof", "__version__", "whorunsit"]
    from whorunsit import Answer, Proof
    from whorunsit import whorunsit as ask
    assert callable(ask) and ask.__module__ == "whorunsit.find"
    assert (Answer.__name__, Proof.__name__) == ("Answer", "Proof")


def test_needs_nothing_but_python():
    for file in HOME.glob("*.py"):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) and not node.level else []
            assert {name.split(".")[0] for name in names} <= sys.stdlib_module_names, file.name


def test_importing_it_does_nothing():
    """No file is written, nobody is called, no key is read."""
    code = ("import sys; hits = []; sys.addaudithook(lambda event, args: hits.append((event, args[:2])) if event.startswith(('socket.connect', 'socket.getaddrinfo', 'subprocess', 'os.system')) "
            "or event == 'open' and isinstance(args[1], str) and set(args[1]) & set('wax+') else None); import whorunsit, whorunsit.cli; print(hits)")
    done = subprocess.run([sys.executable, "-B", "-W", "error", "-c", code], cwd=HOME.parent, capture_output=True, text=True, timeout=60, check=False)
    assert (done.stdout, done.stderr) == ("[]\n", "")
