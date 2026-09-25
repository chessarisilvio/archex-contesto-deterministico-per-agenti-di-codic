# archex

Two small, dependency-free Python scripts that build a per-file token budget
for a repository, plus a placeholder shell script for feeding that budget
into a local llama.cpp-compatible server.

## What it actually does

- `scan_repo.py` walks a directory tree, parses every `.py` file with
  `ast`, and records the module-level symbols (functions, classes, and
  simple `NAME = ...` assignments) and imports it finds. It resolves an
  import to another file in the same tree when possible (only absolute,
  same-project imports; relative imports like `from . import x` are not
  resolved) and writes the result as a JSON dependency graph to
  `repo_graph.json` (or a path you give it).
- `budget.py` reads `repo_graph.json` from the current directory,
  computes a weight per file (`len(imports) + len(symbols)`, minimum 1),
  and splits a total token budget across files proportionally to that
  weight (largest remainder method, so the allocated amounts sum to
  exactly the requested total and every file gets at least 1). It writes
  `budgeted_context.json`.
- `run_llama.sh` reads `budgeted_context.json`, builds a plain-text
  summary of the budgeted files (paths, token budgets, first 10 symbols
  and imports), and sends it as a prompt to either a local `llama-cli`
  binary or an HTTP `/completion` endpoint (e.g. a local llama.cpp
  server). It fails fast with a clear error if `MODEL_PATH` isn't set or
  the model file doesn't exist.

There is no code that reads GPU-specific state, no benchmark data
collected in this repository, and no `src/`, `docs/`, `output/` or
`examples/` directories — despite what an earlier version of this README
claimed, those don't exist here.

## Installation

Requires Python 3.9+ (tested on 3.9/3.11/3.12 in CI; nothing in the code
requires a newer version, but older interpreters are untested).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install .
```

This installs two console scripts, `archex-scan` and `archex-budget`, as
thin wrappers around `scan_repo.py` and `budget.py`. You can also just run
the scripts directly with `python3 scan_repo.py ...` without installing
anything — they have no third-party runtime dependencies.

## Usage

```bash
# Build the dependency graph for a repository (writes repo_graph.json
# in the current directory by default; a second argument overrides the
# output path).
python3 scan_repo.py /path/to/repo

# Split a token budget across the files in repo_graph.json
# (reads repo_graph.json, writes budgeted_context.json, both in the
# current directory).
TOTAL_TOKEN_BUDGET=4096 python3 budget.py

# Send the budgeted context to a running llama.cpp-compatible server or
# CLI. This step needs an actual model and server/binary; it is not
# exercised in CI (see Limitations).
export MODEL_PATH=/path/to/model.gguf
./run_llama.sh
```

## Testing

```bash
pip install -e ".[test]"
pytest
```

The suite (`tests/`) covers symbol/import extraction, dependency
resolution, the budget-allocation invariants (total allocated <= budget,
every file gets >= 1), both scripts' `main()` entry points end to end via
temporary directories, and `run_llama.sh`'s argument validation (missing
`MODEL_PATH`, missing model file). It runs in GitHub Actions on every
push/PR (`.github/workflows/ci.yml`) and needs no GPU.

## Limitations

- **`run_llama.sh` itself is not tested end to end.** Only its fast-fail
  argument checks are covered by tests; actually talking to a llama.cpp
  server or `llama-cli` binary requires a model file and either a GPU or
  a lot of patience, neither of which is available in CI. See
  `README_INTEGRATION.md` for one example setup (GPU/server details in
  there are illustrative, not requirements).
- **Import resolution is best-effort.** `scan_repo.py` only resolves
  absolute imports to a matching `.py` file or package `__init__.py`
  under the scanned directory; relative imports (`from . import x`) are
  never resolved, and dynamic imports (`importlib`, `__import__`) are
  invisible to it.
- **Symbol extraction is shallow.** It records module-level function and
  class names and simple `NAME = value` assignment targets; it does not
  track nested definitions, `__all__`, or re-exports.
- **The budget weight heuristic is simplistic**: `len(imports) +
  len(symbols)`, with no notion of actual token counts or file size.
- No performance numbers are published here because none have been
  measured on real-world repositories.

## License

MIT — see `LICENSE`.
