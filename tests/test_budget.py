import json
import sys

import budget


def test_compute_weight_minimum_is_one():
    assert budget.compute_weight({"imports": [], "symbols": []}) == 1


def test_compute_weight_sums_imports_and_symbols():
    info = {"imports": ["os", "sys"], "symbols": ["foo"]}
    assert budget.compute_weight(info) == 3


def test_allocate_budget_respects_total_and_minimums():
    graph = {
        "files": {
            "a.py": {"imports": ["os"], "symbols": ["foo", "bar"]},
            "b.py": {"imports": [], "symbols": []},
            "c.py": {"imports": ["os", "sys", "json"], "symbols": []},
        },
        "dependencies": [],
    }

    result = budget.allocate_budget(graph, total_budget=100)
    budgets = {f: info["token_budget"] for f, info in result["files"].items()}

    assert sum(budgets.values()) <= 100
    assert all(v >= 1 for v in budgets.values())
    # c.py has the highest weight (3), so it should get the largest share.
    assert budgets["c.py"] >= budgets["a.py"] >= budgets["b.py"]


def test_allocate_budget_empty_graph_returns_graph_unchanged():
    graph = {"files": {}, "dependencies": []}
    result = budget.allocate_budget(graph, total_budget=100)
    assert result == graph


def test_main_reads_repo_graph_and_writes_budgeted_context(tmp_path, monkeypatch):
    graph = {
        "files": {
            "a.py": {"imports": [], "symbols": ["foo"]},
        },
        "dependencies": [],
    }
    (tmp_path / "repo_graph.json").write_text(json.dumps(graph))

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TOTAL_TOKEN_BUDGET", "500")
    monkeypatch.setattr(sys, "argv", ["budget.py"])

    budget.main()

    output = tmp_path / "budgeted_context.json"
    assert output.exists()
    data = json.loads(output.read_text())
    assert data["files"]["a.py"]["token_budget"] == 500


def test_main_rejects_non_integer_budget(tmp_path, monkeypatch, capsys):
    (tmp_path / "repo_graph.json").write_text(json.dumps({"files": {}, "dependencies": []}))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TOTAL_TOKEN_BUDGET", "not-a-number")
    monkeypatch.setattr(sys, "argv", ["budget.py"])

    try:
        budget.main()
        assert False, "expected SystemExit"
    except SystemExit as exc:
        assert exc.code == 1
    assert "must be an integer" in capsys.readouterr().err
