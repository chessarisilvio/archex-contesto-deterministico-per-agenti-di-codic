import json
import subprocess
import sys
from pathlib import Path

import scan_repo


def test_extract_symbols_and_imports(tmp_path):
    src = tmp_path / "mod.py"
    src.write_text(
        "import os\n"
        "from collections import OrderedDict\n"
        "\n"
        "X = 1\n"
        "\n"
        "def foo():\n"
        "    pass\n"
        "\n"
        "class Bar:\n"
        "    pass\n"
    )

    symbols, imports = scan_repo.extract_symbols_and_imports(str(src))

    assert symbols == {"X", "foo", "Bar"}
    assert imports == ["os", "collections"]


def test_extract_symbols_and_imports_skips_syntax_errors(tmp_path):
    src = tmp_path / "broken.py"
    src.write_text("def foo(:\n")

    symbols, imports = scan_repo.extract_symbols_and_imports(str(src))

    assert symbols == set()
    assert imports == []


def test_build_dependency_graph_resolves_local_imports(tmp_path):
    (tmp_path / "a.py").write_text("import b\n\ndef use_b():\n    pass\n")
    (tmp_path / "b.py").write_text("def helper():\n    pass\n")

    graph = scan_repo.build_dependency_graph(str(tmp_path))

    assert set(graph["files"].keys()) == {"a.py", "b.py"}
    assert graph["files"]["a.py"]["imports"] == ["b"]
    assert graph["files"]["b.py"]["symbols"] == ["helper"]
    assert {"from": "a.py", "to": "b.py"} in graph["dependencies"]


def test_build_dependency_graph_missing_repo_raises(tmp_path):
    missing = tmp_path / "does-not-exist"
    try:
        scan_repo.build_dependency_graph(str(missing))
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_main_writes_repo_graph_json(tmp_path, monkeypatch):
    (tmp_path / "a.py").write_text("import os\n\ndef foo():\n    pass\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["scan_repo.py", str(tmp_path)])

    scan_repo.main()

    output = tmp_path / "repo_graph.json"
    assert output.exists()
    data = json.loads(output.read_text())
    assert "a.py" in data["files"]
    assert data["files"]["a.py"]["symbols"] == ["foo"]


def test_cli_writes_custom_output_path(tmp_path):
    (tmp_path / "a.py").write_text("def foo():\n    pass\n")
    out_path = tmp_path / "graph.json"

    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parents[1] / "scan_repo.py"),
         str(tmp_path), str(out_path)],
        capture_output=True,
        text=True,
        check=True,
    )

    assert "Repository graph written to" in result.stdout
    assert out_path.exists()
    data = json.loads(out_path.read_text())
    assert data["files"]["a.py"]["symbols"] == ["foo"]
